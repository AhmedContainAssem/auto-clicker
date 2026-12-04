"""
Ultra-low-resource auto-clicker execution engine.
Optimized for 0% idle CPU and minimal RAM footprint (<10MB).
Uses standard library only (ctypes, time, random, threading).
"""

import random
import threading
from hardware_input import UltraLightHardwareInput


class HumanTimingProfile:
    """
    Generates organic human-like keypress dwell and inter-press intervals using:
    - Bounded right-skewed Gaussian sampling (clusters naturally around user cadence)
    - Autocorrelated rhythm drift (AR(1) motor tempo shifts across taps)
    - Proportional jitter scaling so larger delays stay natural
    - Periodic subtle micro-pauses simulating human attention/finger resets
    """

    DRIFT_PERSISTENCE = 0.72
    DRIFT_INNOVATION = 0.28
    DRIFT_MAX_SIGMA = 1.5
    PROPORTIONAL_JITTER_RATIO = 0.22
    MIN_SLEEP_SECONDS = 0.002
    PAUSE_MIN_CYCLES = 18
    PAUSE_MAX_CYCLES = 40

    def __init__(self, rng=None):
        self._rng = rng or random.Random()
        self._drift = 0.0
        self._cycles_until_pause = self._roll_pause_interval()

    def reset(self):
        """Resets drift state and micro-pause cadence for a new run."""
        self._drift = 0.0
        self._cycles_until_pause = self._roll_pause_interval()

    def _roll_pause_interval(self) -> int:
        return self._rng.randint(self.PAUSE_MIN_CYCLES, self.PAUSE_MAX_CYCLES)

    def _bounded_gauss(self, mean: float, std_dev: float, low: float, high: float) -> float:
        if high <= low:
            return low
        sample = self._rng.gauss(mean, std_dev)
        return max(low, min(high, sample))

    def _advance_drift(self) -> float:
        innovation = self._rng.gauss(0.0, 1.0)
        next_drift = self.DRIFT_PERSISTENCE * self._drift + self.DRIFT_INNOVATION * innovation
        self._drift = max(-self.DRIFT_MAX_SIGMA, min(self.DRIFT_MAX_SIGMA, next_drift))
        return self._drift

    def sample_dwell(self, min_dwell: float, max_dwell: float) -> float:
        """Samples a frame-safe, slightly right-skewed key-hold duration."""
        span = max(0.0, max_dwell - min_dwell)
        mean = min_dwell + 0.42 * span
        std_dev = max(0.002, span * 0.26)
        return self._bounded_gauss(mean, std_dev, min_dwell, max_dwell)

    def sample_sleep(self, base_delay: float, jitter_amount: float) -> float:
        """Samples an inter-press wait interval with proportional bell-curve jitter and micro-pauses."""
        drift = self._advance_drift()
        spread = max(jitter_amount, base_delay * self.PROPORTIONAL_JITTER_RATIO)
        std_dev = max(0.002, spread * 0.45)

        # Drift shifts tempo ~10% smoothly across consecutive presses
        target_mean = base_delay * (1.0 + 0.07 * drift)
        low = max(self.MIN_SLEEP_SECONDS, base_delay - spread)
        high = max(low, base_delay + spread * 1.25)
        sleep_time = self._bounded_gauss(target_mean, std_dev, low, high)

        self._cycles_until_pause -= 1
        if self._cycles_until_pause <= 0:
            self._cycles_until_pause = self._roll_pause_interval()
            pause_extra = self._bounded_gauss(
                mean=max(0.06, base_delay * 0.9),
                std_dev=max(0.02, base_delay * 0.3),
                low=0.04,
                high=max(0.18, min(0.28, base_delay * 1.8)),
            )
            sleep_time += pause_extra

        return sleep_time


class AutoClicker:
    """
    Micro-footprint automation core.
    - Zero busy-waiting: uses OS thread sleeping synchronized with winmm 1ms timer
    - Fast mutex-free state reads
    - Direct scancode hardware triggers with organic HumanTimingProfile
    """

    def __init__(
        self,
        target='f',
        is_mouse=False,
        mode='rapid',  # 'rapid' | 'hold'
        delay=0.05,    # 50ms (20 CPS)
        humanize=True,
        jitter_amount=0.012,
        min_dwell=0.030,
        max_dwell=0.065
    ):
        self.target = str(target).lower().strip()
        self.is_mouse = bool(is_mouse)
        self.mode = mode
        self.delay = max(0.001, float(delay))
        self.humanize = bool(humanize)
        self.jitter_amount = float(jitter_amount)
        self.min_dwell = float(min_dwell)
        self.max_dwell = float(max_dwell)

        self.is_running = False
        self._thread = None
        self._stop_event = threading.Event()
        self._hw = UltraLightHardwareInput()
        self._timing = HumanTimingProfile()

    def update_config(self, **kwargs):
        """Hot-updates configuration without thread restarts."""
        if 'target' in kwargs:
            self.target = str(kwargs['target']).lower().strip()
        if 'is_mouse' in kwargs:
            self.is_mouse = bool(kwargs['is_mouse'])
        if 'mode' in kwargs:
            self.mode = kwargs['mode']
        if 'delay' in kwargs:
            self.delay = max(0.001, float(kwargs['delay']))
        if 'humanize' in kwargs:
            self.humanize = bool(kwargs['humanize'])
        if 'jitter_amount' in kwargs:
            self.jitter_amount = float(kwargs['jitter_amount'])
        if 'min_dwell' in kwargs:
            self.min_dwell = float(kwargs['min_dwell'])
        if 'max_dwell' in kwargs:
            self.max_dwell = float(kwargs['max_dwell'])

    def toggle(self) -> bool:
        if self.is_running:
            self.stop()
        else:
            self.start()
        return self.is_running

    def start(self):
        if not self.is_running:
            self._stop_event.clear()
            self._timing.reset()
            self.is_running = True
            self._thread = threading.Thread(target=self._worker_loop, daemon=True)
            self._thread.start()

    def stop(self):
        if self.is_running:
            self.is_running = False
            self._stop_event.set()
            worker = self._thread
            if worker is not None and worker.is_alive() and threading.current_thread() is not worker:
                worker.join(timeout=0.3)
            self._release_safe()

    def _release_safe(self):
        try:
            if self.is_mouse:
                self._hw.mouse_up(self.target)
            else:
                self._hw.key_up(self.target)
        except Exception:
            pass

    def _worker_loop(self):
        # 1. Continuous Hold Mode
        if self.mode == 'hold':
            if self.is_mouse:
                self._hw.mouse_down(self.target)
            else:
                self._hw.key_down(self.target)

            # Wait on stop_event (0% CPU, OS kernel suspends thread until set)
            self._stop_event.wait()
            self._release_safe()
            return

        # 2. Rapid Burst Mode
        while not self._stop_event.is_set():
            if self.humanize:
                dwell = self._timing.sample_dwell(self.min_dwell, self.max_dwell)
                sleep_time = self._timing.sample_sleep(self.delay, self.jitter_amount)
            else:
                dwell = self.min_dwell
                sleep_time = self.delay

            self._hw.trigger_press(self.target, self.is_mouse, dwell)
            self._stop_event.wait(sleep_time)
