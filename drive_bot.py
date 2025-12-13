from hub import port, motion_sensor, light_matrix, sound, light, button
import color
import runloop
import time
import motor_pair
import motor

accelerate = True
run_generator = True
runSmall = True

lastAngle = 0
oldAngle = 0
gyroValue = 0

# PID value Definition
pRegler = 0.0
iRegler = 0.0
dRegler = 0.0
pReglerLight = 0.0
iReglerLight = 0.0
dReglerLight = 0.0

"""
Initialize color Sensors
left sensor: port F
right sensor: port E
"""
colorE = ColorSensor('E')   # Tune ports based on your robot configuration
colorF = ColorSensor('F')   # Tune ports based on your robot configuration
smallMotorA = motor('A')    # Tune ports based on your robot configuration
smallMotorD = motor('D')    # Tune ports based on your robot configuration

#Set variables based on robot
circumference = 17.6    # circumference of the smaller wheel powered by the robot in cm
sensordistance = 7      # distance between the two light sensors in cm. Used in Tangent alignment 6.4 in studs

cancel = False
inMain = True

class DriveBase:
    def __init__(self, hub, leftMotor, rightMotor, motorPair):
        self.leftMotor = leftMotor
        self.rightMotor = rightMotor
        self.motorPair = motorPair
        motor_pair.pair(motorPair, leftMotor, rightMotor)

    def gyroRotation(
        self, angle, startspeed, maxspeed, endspeed, 
        addspeed = 0.3, brakeStart = 0.7, rotate_mode = 0, 
        stopMethod = None, generator = None, stop = True):
        """
            This is the function that we use to make the robot turn the length of a specific angle or for the robot to turn until it senses a line. Even in this function the robot
            can accelerate and slow down. It also has Gyrosensor calibrations based on our experimental experience.
            Parameters
            -------------
            angle: The angle which the robot is supposed to turn. Use negative numbers to turn counterclockwise. Type: Integer. Default value: No default value
            startspeed: The speed which the robot is supposed to start at. Type: Integer. Default: No default value
            maxspeed: The highest speed at which the robot drives. Type: Integer. Default: No default value
            endspeed: The speed which the robot achieves at the end of the function. Type: Integer. Default: No default value
            addspeed: The percentage after which the robot reaches the maxspeed. Type: Float. Default: No default value
            brakeStart: The percentage after which the robot starts slowing down until it reaches endspeed. Type: Float. Default: No default value
            rotate_mode: Different turning types. 0: Both motors turn, robot turns on the spot. 1: Only the outer motor turns, resulting in a corner. Type: Integer. Default: 0
            stopMethod: the Stopmethod the robot uses to stop. If no stopMethod is passed stopDistance is used instead. Default: stopDistance
            generator:  the generator that runs something parallel while driving. Default: No default value
            stop: the boolean that determines whether the robot should stop the motors after driving or not. Default: True
        """

        if cancel:
            return

        global run_generator, runSmall

        if generator == None:
            run_generator = False

        if rotate_mode == 0:
            startspeed = abs(startspeed)
            maxspeed = abs(maxspeed)
            endspeed = abs(endspeed)

        speed = startspeed

        # set standard variables
        rotatedDistance = 0
        steering = 1

        accelerateDistance = abs(angle * addspeed) 
        deccelerateDistance = abs(angle * (1 - brakeStart))

        # gyro sensor calibration
        angle = angle * (2400/2443)     # experimental value based on 20 rotations of the robot

        # Setting variables based on inputs
        loop = True
        gyroStartValue = getGyroValue() # Yaw angle used due to orientation of the self.hub. This might need to be changed
        brakeStartValue = (angle + gyroStartValue) * brakeStart

        # Inversion of steering value for turning counter clockwise
        if angle < 0:
            steering = -1

        while loop:
            if cancel:
                break

            if run_generator: # run parallel code execution
                next(generator)

            oldRotatedDistance = rotatedDistance
            rotatedDistance = getGyroValue() # Yaw angle used due to orientation of the self.hub. This might need to be changed
            speed = speedCalculation(speed, startspeed, maxspeed, endspeed, accelerateDistance, deccelerateDistance, brakeStartValue, abs(1), abs(0))
                        
            # Checking for variants, Both Motors turn, robot moves on the spot
            if rotate_mode == 0:
                motor_pair.move_tank(self.motorPair, int(speed) * steering, -int(speed) * steering)

            #Only outer motor turns, robot has a wide turning radius            
            elif rotate_mode == 1:
                if angle * speed > 0:
                    self.leftMotor.start_at_power(- int(speed))
                else:
                    self.rightMotor.start_at_power(+ int(speed))

            if stopMethod != None:
                if stopMethod.loop():
                    loop = False
                    break
            elif abs(angle) <= abs(rotatedDistance - gyroStartValue):                   
                    loop = False
                    break

        # Stops movement motors for increased accuracy while stopping
        if stop:
            motor_pair.stop(self.motorPair)

        run_generator = True
        runSmall = True
        return


    def gyroStraightDrive(
        self, distance, startspeed, maxspeed, 
        endspeed, addspeed = 0.3, brakeStart = 0.7, 
        stopMethod=None, offset = 0, generator = None, stop = True):
        """
            This is the function that we use to make the robot go forwards or backwards without drifting. It can accelerate, it can slow down and there's also PID. You can set the values
            in a way where you can either drive until the entered distance has been achieved or until the robot senses a line.
            Parameters
            -------------
            distance: the distance that the robot is supposed to drive. Type: Integer. Default: No default value
            speed: The speed which the robot is supposed to start at. Type: Integer. Default: No default value
            maxspeed: The highest speed at which the robot drives. Type: Integer. Default: No default value
            endspeed: The speed which the robot achieves at the end of the function. Type: Integer. Default: No default value
            addspeed: The speed which the robot adds in order to accelerate. Type: Float. Default: 0.2
            brakeStart: The value which we use to tell the robot after what percentage of the distance we need to slow down. Type: Float. Default: 0.8
            port: This value tells the program whether the robot is supposed to check for a black line with the specified light snsor. Type: String. Default: 0
            lightValue: This value tells the program the value the robot should stop at if port sees it. Type: Integer. Default: 0
            align_variant: Tells the robot to align itself to a line if it sees one. 0: No alignment. 1: standard alignment. 2: tangent based alignment Type: Integer. Default: 0
            detectLineStart: The value which we use to tell the robot after what percentage of the distance we need to look for the line to drive to. Type: Float. Default: 0
            offset: The value sends the robot in a direction which is indicated by the value entered. Type: Integer. Default: 0
            generator: Function executed while robot is executing gyroStraightDrive. Write the wanted function and its parameters here. Type: . Default: 0
            stopMethod: the Stopmethod the robot uses to stop. If no stopMethod is passed stopDistance is used instead. Default: stopDistance
            generator:  the generator that runs something parallel while driving. Default: No default value
            stop: the boolean that determines whether the robot should stop the motors after driving or not. Default: True
        """

        if cancel:
            return

        global run_generator, runSmall
        global pRegler, iRegler, dRegler
        
        if generator == None:
            run_generator = False

        # Set starting speed of robot
        speed = startspeed

        # Sets PID values
        change = 0
        old_change = 0
        integral = 0
        steeringSum = 0

        invert = -1

        # Sets values based on user inputs
        loop = True

        gyroStartValue = getGyroValue()

        # Error check for distance
        if distance < 0:
            print('ERR: distance < 0')
            distance = abs(distance)

        # Calulation of degrees the motors should turn to
        # 17.6 is wheel circumference in cm. You might need to adapt it
        rotateDistance = (distance / 17.6) * 360
        accelerateDistance = rotateDistance * addspeed
        deccelerateDistance = rotateDistance * (1 - brakeStart)

        # Inversion of target rotation value for negative values
        if speed < 0:
            invert = 1

        # Calculation of braking point
        self.left_Startvalue = hub.motor.relative_position(self.leftMotor)
        self.right_Startvalue = hub.motor.relative_position(self.rightMotor)
        brakeStartValue = brakeStart * rotateDistance
        drivenDistance = getDrivenDistance(self)

        while loop:
            if cancel:
                break
            if run_generator: #run parallel code execution
                next(generator)

            # Calculation of driven distance and PID values
            oldDrivenDistance = drivenDistance
            drivenDistance = getDrivenDistance(self)

            pidCalculation(speed)
            change = getGyroValue() - gyroStartValue # yaw angle used due to orientation of the self.hub
            currenSteering = (change * pRegler + integral * iRegler + dRegler * (change - old_change)) + offset + steeringSum*0.02
            currenSteering = max(-100, min(currenSteering, 100))
            # print("steering: " + str(currenSteering) + " gyro: " + str(change) + " integral: " + str(integral))

            steeringSum += change
            integral += change - old_change
            old_change = change

            # Calculation of speed based on acceleration and braking, calculation of steering value for robot to drive perfectly straight
            speed = speedCalculation(speed, startspeed,maxspeed, endspeed, accelerateDistance, deccelerateDistance, brakeStartValue, drivenDistance, oldDrivenDistance)
            self.movement_motors.start_at_power(int(speed), invert * int(currenSteering))

            if stopMethod != None:
                if stopMethod.loop():
                    loop = False
            elif rotateDistance < drivenDistance:                   
                    loop = False


        if stop:
            self.movement_motors.stop()
    
        run_generator = True
        runSmall = True
        return



def resetGyroValue():
    global gyroValue
    hub.motion.reset_yaw(0)
    gyroValue = 0

def getGyroValue():
    """
    Returns the absolute gyro value
    This method is used to return the absolute gyro Angle and the angle returned by this method doesn't reset at 180 degree
    """
    global lastAngle
    global oldAngle
    global gyroValue

    # Gets the angle returned by the spike prime program. The problem is the default get_yaw_angle resets at 180 and -179 back to 0
    angle = hub.motion_sensor.get_yaw_angle()

    if angle != lastAngle:
        oldAngle = lastAngle
        
    lastAngle = angle

    if angle == 179 and oldAngle == 178:
        hub.motion.reset_yaw(0)     #reset
        gyroValue += 179
        angle = 0
    
    if angle == -180 and oldAngle == -179:
        hub.motion.reset_yaw(0)     #reset
        gyroValue -= 180   
        angle = 0

    return gyroValue + angle

##
# Returns the driven distance in degrees
##
def getDrivenDistance(data):
    # print(        str(abs(hub.motor.relative_position(data.leftMotor) - data.left_Startvalue)) + 
    #   " .:. " +   str(abs(hub.motor.relative_position(data.rightMotor) - data.right_Startvalue)))
    drivenDistance = (
                    abs(hub.motor.relative_position(data.leftMotor) - data.left_Startvalue) + 
                    abs(hub.motor.relative_position(data.rightMotor) - data.right_Startvalue) ) / 2
    return drivenDistance


def defaultClass(object, db):
    object.db = db
    object.leftMotor = db.leftMotor
    object.rightMotor = db.rightMotor
    object.left_Startvalue  = abs(hub.motor.relative_position(data.leftMotor))
    object.right_Startvalue = abs(hub.motor.relative_position(data.rightMotor)
    return object


def speedCalculation(
    speed, startspeed, maxspeed, endspeed, 
    accelerateDistance, deccelerateDistance, 
    brakeStartValue, drivenDistance, oldDrivenDistance):
    """
        Used to calculate all the speeds in out programs. Done seperatly to reduce redundancy. Brakes and accelerates
        Parameters
        -------------
        speed: The current speed the robot has
        startspeed: Speed the robot starts at. Type: Integer. Default: No default value.
        maxspeed: The maximum speed the robot reaches. Type: Integer. Default: No default value.
        endspeed: Speed the robot aims for while braking, minimum speed at the end of the program. Type: Integer. Default: No default value.
        addspeed: Percentage of the distance after which the robot reaches the maximum speed. Type: Integer. Default: No default value.
        brakeStartValue: Percentage of the driven distance after which the robot starts braking. Type: Integer. Default: No default value.
        drivenDistance: Calculation of the driven distance in degrees. Type: Integer. Default: No default value.
    """    

    addSpeedPerDegree = (maxspeed - startspeed) / accelerateDistance 
    subSpeedPerDegree = (maxspeed - endspeed) / deccelerateDistance
    
    subtraction = (abs(drivenDistance) - abs(oldDrivenDistance) if abs(drivenDistance) - abs(oldDrivenDistance) >= 1 else 1) * subSpeedPerDegree
    addition = (abs(drivenDistance) - abs(oldDrivenDistance) if abs(drivenDistance) - abs(oldDrivenDistance) >= 1 else 1) * addSpeedPerDegree

    if abs(drivenDistance) > abs(brakeStartValue):
        if abs(speed) > abs(endspeed):
            speed = speed - subtraction
            
    elif abs(speed) < abs(maxspeed):
        speed = speed + addition

    return speed


def breakFunction(args):
    """
    Allows you to manually stop currently executing round but still stays in main. 
    This is much quicker and more reliable than pressing the center button.
    """
    global cancel, inMain
    if not inMain:
        cancel = True


# def motorResistance(speed, port, resistancevalue):
#     """
#     lets the motor stop when it hits an obstacle
#     """
#     if abs(resistancevalue) > abs(speed):
#         return
        
#     if cancel:
#         return

#     if port == "A":
#         smallMotorA.start_at_power(speed)
#         while True:
#             old_position = smallMotorA.get_position()
#             wait_for_seconds(0.4)
#             if abs(old_position - smallMotorA.get_position())<resistancevalue or cancel:
#                 smallMotorA.stop()
#                 print("detected stalling")
#                 return

#     elif port == "D":
#         smallMotorD.start_at_power(speed)
#         while True:
#             old_position = smallMotorD.get_position()
#             wait_for_seconds(0.4)
#             if abs(old_position - smallMotorD.get_position())<resistancevalue or cancel:
#                 smallMotorD.stop()
#                 print("detected stalling")
#                 return
#     else:
#         print("wrong port selected. Select A or D")
#         return

def pidCalculation(speed):
    #golbally sets PID values based on current speed of the robot, allows for fast and accurate driving
    global pRegler
    global iRegler
    global dRegler

    # Important note: These PID values are experimental and based on our design for the robot. 
    # You will need to adjust them manually. You can also set them statically as you can see below
    if speed > 0:
        pRegler = -0.17 * speed + 12.83
        iRegler = 12
        dRegler = 1.94 * speed - 51.9
        if pRegler < 3.2:
            pRegler = 3.2
    else:
        pRegler = (11.1 * abs(speed))/(0.5 * abs(speed) -7) - 20
        iRegler = 10
        #iRegler = 0.02
        dRegler = 1.15**(- abs(speed)+49) + 88
    
def pidCalculationLight(speed):
    # Sets the PID values for the lineFollower based on current speed. Allows for accurate and fast driving
    # Important note: these PID values are experimental and based on our design for the robot. You will need to adjust them. See above on how to do so
    global pReglerLight
    global dReglerLight

    pReglerLight = -0.04 * speed + 4.11
    dReglerLight = 0.98 * speed - 34.2
    #set hard bottom for d value, as otherwise the values don't work
    if dReglerLight < 5:
        dReglerLight = 5


def driveMotor(rotations, speed, port):
    """
    Allows you to drive a small motor in parallel to driving with gyroStraightDrive
    Parameters
    -------------
    rotations: the rotations the motor turns
    speed: the speed at which the motor turns
    port: the motor used. Note: this cannot be the same motors as configured in the motor Drivebase
    """           
    global runSmall
    global run_generator

    if cancel:
        runSmall = False
        run_generator = False

    while runSmall:
        hub.motor.reset_relative_position(port, 0)

        loop_small = True
        while loop_small:
            drivenDistance = hub.motor.relative_position(port)
            hub.motor.run(port, speed)
            if (abs(drivenDistance) > abs(rotations) * 360):
                loop_small = False
            if cancel:
                loop_small = False
            yield

        hub.motor.stop(port, motor.BRAKE)
        runSmall = False
        run_generator = False
    yield

