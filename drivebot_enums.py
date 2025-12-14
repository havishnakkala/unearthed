class TurnAngle():
    """
    Standard turn angles in degrees.
    Negative = left turn
    Positive = right turn
    """
    LEFT_005 = -5
    LEFT_010 = -10
    LEFT_015 = -15
    LEFT_030 = -30
    LEFT_045 = -45
    LEFT_060 = -60
    LEFT_090 = -90
    LEFT_120 = -120
    LEFT_150 = -150
    LEFT_179 = -179

    RIGHT_005 = 5
    RIGHT_010 = 10
    RIGHT_015 = 15
    RIGHT_030 = 30
    RIGHT_045 = 45
    RIGHT_060 = 60
    RIGHT_090 = 90
    RIGHT_120 = 120
    RIGHT_150 = 150
    RIGHT_179 = 179


class TravelDistance():
    """
    Standard travel distances in millimeters.
    Positive = forward
    Negative = reverse
    """
    FORWARD_100MM = 100
    FORWARD_200MM = 200
    FORWARD_300MM = 300
    FORWARD_400MM = 400
    FORWARD_500MM = 500
    FORWARD_600MM = 600
    FORWARD_800MM = 800

    REVERSE_100MM = -100
    REVERSE_200MM = -200
    REVERSE_300MM = -300
    REVERSE_400MM = -400
    REVERSE_500MM = -500
    REVERSE_600MM = -600
    REVERSE_800MM = -800


# -----------------------------------------
# Usage helpers: always produce signed int
# -----------------------------------------

def db_left(angle):
    """
    Return signed degrees for a LEFT turn.
    Usage accepts:
      - positive int (e.g., left(30))
      - TurnAngle enum (e.g., left(TurnAngle.LEFT_30))
    Output:
      - negative int (e.g., -30)
    """
    return -abs(int(angle))


def db_right(angle):
    """
    Return signed degrees for a RIGHT turn.
    Output is positive.
    """
    return abs(int(angle))


def db_forward(distance):
    """
    Return signed mm for FORWARD travel.
    Output is positive.
    """
    return abs(int(distance))


def db_reverse(distance):
    """
    Return signed mm for REVERSE travel.
    Output is negative.
    """
    return -abs(int(distance))