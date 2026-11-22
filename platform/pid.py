# =========================
# pid.py
# =========================

class PID:
    """
    PID controller (we mostly use PD for FLL driving).

    error = target - current
    output = correction value
    """

    def __init__(self, kp, ki=0.0, kd=0.0, integralLimit=200.0):
        self.kp = float(kp)
        self.ki = float(ki)
        self.kd = float(kd)
        self.integralLimit = abs(float(integralLimit))
        self.reset()

    def reset(self):
        self.integral = 0.0
        self.previousError = 0.0
        self.previousTimeMs = nowMs()

    def update(self, error):
        currentMs = nowMs()
        dtMs = max(1, currentMs - self.previousTimeMs)
        self.previousTimeMs = currentMs
        dt = dtMs / 1000.0

        # I term (usually 0 in our robot)
        self.integral += error * dt
        self.integral = clamp(self.integral, -self.integralLimit, self.integralLimit)

        # D term
        derivative = (error - self.previousError) / dt
        self.previousError = error

        # Output
        return (self.kp * error) + (self.ki * self.integral) + (self.kd * derivative)


print("BOOT PLATFORM pid.py LOADED | modified __SOURCE_MODIFIED_UTC__")
