
# -*- coding: utf-8 -*-
from __future__ import print_function
import argparse
import os
import math
import sys
import time
import qi


class MovementBridge(object):
    def __init__(self, session):
        self.session = session
        self.motion = session.service("ALMotion")
        self.memory = session.service("ALMemory")
        self.student_positions = {
            "studentA": {"angle_rad": math.radians(70.0), "distance_m": 1.2},
            "studentB": {"angle_rad": math.radians(0.0), "distance_m": 1.2},
            "studentC": {"angle_rad": math.radians(-70.0), "distance_m": 2.0},
        }
        self.front_forward_pos = None

    def setup(self):
        if not self.motion.robotIsWakeUp():
            self.motion.wakeUp()
        self.motion.setOrthogonalSecurityDistance(0.2)
        self.motion.setTangentialSecurityDistance(0.07)
        self.motion.moveInit()
        time.sleep(0.5)
        try:
            self.front_forward_pos = self.motion.getRobotPosition(True)
        except Exception:
            self.front_forward_pos = None

    def clean(self):
        try:
            self.motion.stopMove()
        except Exception:
            pass

    def turn_head(self, angle_rad, speed=0.2):
        self.motion.setAngles("HeadYaw", angle_rad, speed)

    def nod_head(self, angle_rad, speed=0.2):
        self.motion.setAngles("HeadPitch", angle_rad, speed)

    def turn_body(self, angle_rad):
        self.motion.setTangentialSecurityDistance(0.05)
        try:
            self.motion.moveTo(0.0, 0.0, angle_rad)
        finally:
            self.motion.setTangentialSecurityDistance(0.07)

    def move_forward_distance(self, distance_m):
        if distance_m <= 0.01:
            return
        self.motion.moveTo(distance_m, 0.0, 0.0)

    def move_studentA(self):
        self.turn_body(self.student_positions["studentA"]["angle_rad"])
        time.sleep(0.5)
        self.move_forward_distance(self.student_positions["studentA"]["distance_m"])
        time.sleep(0.5)

    def move_studentB(self):
        self.turn_body(self.student_positions["studentB"]["angle_rad"])
        time.sleep(0.5)
        self.move_forward_distance(self.student_positions["studentB"]["distance_m"])
        time.sleep(0.5)

    def move_studentC(self):
        self.turn_body(self.student_positions["studentC"]["angle_rad"])
        time.sleep(0.5)
        self.move_forward_distance(self.student_positions["studentC"]["distance_m"])
        time.sleep(0.5)

    def return_A(self):
        self.turn_body(math.radians(180.0))
        time.sleep(0.5)
        self.move_forward_distance(self.student_positions["studentA"]["distance_m"])
        time.sleep(0.5)
        self.turn_body(math.radians(110.0))
        time.sleep(1.0)

    def return_B(self):
        self.turn_body(math.radians(180.0))
        time.sleep(0.5)
        self.move_forward_distance(self.student_positions["studentB"]["distance_m"])
        time.sleep(0.5)
        self.turn_body(math.radians(180.0))
        time.sleep(1.0)

    def return_C(self):
        self.turn_body(math.radians(180.0))
        time.sleep(0.5)
        self.move_forward_distance(self.student_positions["studentC"]["distance_m"])
        time.sleep(0.5)
        self.turn_body(math.radians(-110.0))
        time.sleep(1.0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--ip', type=str, default=os.environ.get('PEPPER_IP', '10.201.168.249'))
    parser.add_argument('--port', type=int, default=int(os.environ.get('PEPPER_PORT', '9559')))
    parser.add_argument('--action', required=True)
    parser.add_argument('--angle-deg', type=float, default=0.0)
    parser.add_argument('--speed', type=float, default=0.2)
    args = parser.parse_args()

    session = qi.Session()
    try:
        session.connect('tcp://{}:{}'.format(args.ip, args.port))
    except RuntimeError:
        print("Can't connect to robot. Check IP and port.")
        sys.exit(1)

    bridge = MovementBridge(session)
    try:
        bridge.setup()
        action = args.action
        if action == 'turn_head':
            bridge.turn_head(math.radians(args.angle_deg), args.speed)
        elif action == 'nod_head':
            bridge.nod_head(math.radians(args.angle_deg), args.speed)
        elif action == 'move_studentA':
            bridge.move_studentA()
        elif action == 'move_studentB':
            bridge.move_studentB()
        elif action == 'move_studentC':
            bridge.move_studentC()
        elif action == 'return_A':
            bridge.return_A()
        elif action == 'return_B':
            bridge.return_B()
        elif action == 'return_C':
            bridge.return_C()
        else:
            print('Unknown action: {}'.format(action))
            sys.exit(2)
    finally:
        bridge.clean()


if __name__ == '__main__':
    main()
