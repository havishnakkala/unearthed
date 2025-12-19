import math

class BotPivotShift:
    """
    True pivot kinematics for a differential-drive robot.

    ASSUMPTIONS
    -----------
    • Robot pivots about ONE wheel (the other wheel moves).
    • Pose is tracked at the AXLE MIDPOINT.
    • Coordinate frame:
        +Y : forward
        -Y : backward
        +X : right
        -X : left
    • yaw = 0° means robot is facing +Y.
    """

    def __init__(self, wheel_track_width_mm):
        """
        Parameters
        ----------
        wheel_track_width_mm : float
            Distance between left and right wheels (center-to-center).
        """
        self.track_width_mm = float(wheel_track_width_mm)
        self.half_track_mm = self.track_width_mm / 2.0

    # ------------------------------------------------------------
    # Low-level helpers
    # ------------------------------------------------------------

    @staticmethod
    def _rotation_cos_sin(angle_deg):
        """
        Returns cos(theta), sin(theta) for an angle in degrees.
        """
        radians = angle_deg * math.pi / 180.0
        return math.cos(radians), math.sin(radians)

    def _robot_frame_to_world(self, yaw_deg, x_robot, y_robot):
        """
        Convert a vector from robot frame to world frame.

        Robot frame:
          x_robot : right
          y_robot : forward
        """
        cos_yaw, sin_yaw = self._rotation_cos_sin(yaw_deg)

        x_world = x_robot * cos_yaw - y_robot * sin_yaw
        y_world = x_robot * sin_yaw + y_robot * cos_yaw

        return x_world, y_world

    def _wheel_position_world(self, axle_x, axle_y, yaw_deg, pivot_side):
        """
        Compute world coordinates of the stationary wheel
        (pivot center).

        pivot_side:
          "left"  -> left wheel fixed
          "right" -> right wheel fixed
        """
        if pivot_side == "left":
            wheel_offset_x = -self.half_track_mm
        else:
            wheel_offset_x = +self.half_track_mm

        wheel_offset_y = 0.0

        dx_world, dy_world = self._robot_frame_to_world(
            yaw_deg,
            wheel_offset_x,
            wheel_offset_y
        )

        return axle_x + dx_world, axle_y + dy_world

    # ------------------------------------------------------------
    # Core true-pivot computation
    # ------------------------------------------------------------

    def apply_single_pivot(self,
                           axle_x,
                           axle_y,
                           yaw_deg,
                           pivot_side,
                           delta_yaw_deg):
        """
        Apply ONE true pivot step.

        Parameters
        ----------
        axle_x, axle_y : float
            Current axle midpoint position (mm).
        yaw_deg : float
            Current robot yaw (degrees).
        pivot_side : str
            "left" or "right" — which wheel is stationary.
        delta_yaw_deg : float
            Signed yaw change:
              +ve : counter-clockwise (CCW)
              -ve : clockwise (CW)

        Returns
        -------
        new_axle_x, new_axle_y, new_yaw_deg
        """
        # 1) Determine pivot center (stationary wheel)
        pivot_x, pivot_y = self._wheel_position_world(
            axle_x, axle_y, yaw_deg, pivot_side
        )

        # 2) Rotate axle midpoint around pivot center
        cos_d, sin_d = self._rotation_cos_sin(delta_yaw_deg)

        rel_x = axle_x - pivot_x
        rel_y = axle_y - pivot_y

        new_axle_x = pivot_x + (rel_x * cos_d - rel_y * sin_d)
        new_axle_y = pivot_y + (rel_x * sin_d + rel_y * cos_d)

        # 3) Update yaw
        new_yaw_deg = yaw_deg + delta_yaw_deg

        return new_axle_x, new_axle_y, new_yaw_deg

    # ------------------------------------------------------------
    # High-level sequence runner
    # ------------------------------------------------------------

    def run_pivot_sequence(self,
                           pivot_steps,
                           start_yaw_deg=0.0):
        """
        Execute a sequence of true pivot steps.

        Parameters
        ----------
        pivot_steps : list of tuples
            Each tuple is:
              (pivot_side, delta_yaw_deg)

            Example:
              ("left",  -30)
              ("right", +30)

        start_yaw_deg : float
            Initial yaw (default 0°).

        Returns
        -------
        dx, dy, dyaw, left_mm, right_mm, forward_mm, reverse_mm
        """
        axle_x = 0.0
        axle_y = 0.0
        yaw_deg = float(start_yaw_deg)

        for pivot_side, delta_yaw in pivot_steps:
            axle_x, axle_y, yaw_deg = self.apply_single_pivot(
                axle_x,
                axle_y,
                yaw_deg,
                pivot_side,
                float(delta_yaw)
            )

        dx = axle_x
        dy = axle_y
        dyaw = yaw_deg - start_yaw_deg

        # Decompose into magnitudes
        left_mm    = -dx if dx < 0 else 0.0
        right_mm   =  dx if dx > 0 else 0.0
        forward_mm =  dy if dy > 0 else 0.0
        reverse_mm = -dy if dy < 0 else 0.0

        return dx, dy, dyaw, left_mm, right_mm, forward_mm, reverse_mm

    # ------------------------------------------------------------
    # Predefined pivot patterns (your use case)
    # ------------------------------------------------------------

    @staticmethod
    def left_lateral_wiggle(angle_deg):
        """
        Sequence intended to create NET LEFT shift
        while cancelling forward/reverse drift:

          pivot_left(-a)
          pivot_right(+a)
          pivot_left(+a)
          pivot_right(-a)
        """
        a = float(angle_deg)
        return [
            ("left",  -a),
            ("right", +a),
            ("left",  +a),
            ("right", -a),
        ]

    @staticmethod
    def right_lateral_wiggle(angle_deg):
        """
        Mirror of left_lateral_wiggle to move RIGHT.
        """
        a = float(angle_deg)
        return [
            ("right", -a),
            ("left",  +a),
            ("right", +a),
            ("left",  -a),
        ]
