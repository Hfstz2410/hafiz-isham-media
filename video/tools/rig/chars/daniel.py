"""Daniel: cut config (source drawn facing screen-left, 1024x1536). Short sleeves -> geometric elbow split."""
import numpy as np
SOURCE = "rig_pose.png"
J = {
    "root": (495, 760), "waist": (495, 720), "neck_base": (505, 365), "head": (505, 320),
    "shoulder_far": (370, 445), "shoulder_near": (635, 432),
    "elbow_far": (325, 628), "elbow_near": (668, 625),
    "wrist_far": (276, 785), "wrist_near": (716, 785),
    "hip_far": (430, 830), "hip_near": (560, 830),
    "knee_far": (418, 1105), "knee_near": (583, 1105),
    "ankle_far": (408, 1392), "ankle_near": (614, 1392),
}
RS, RK, RE, ELBOW_R, WRIST_R = 22, 50, 27, 29, 19
SKIN_ELBOW = True
HEAD_MAX_Y, NECK_CUT, NECK_X = 335, 362, (462, 550)
CUFF_Y, TORSO_CUT, LEG_X = 600, 720, 495
TORSO_EXT_X = (392, 600)

def cloth(R, G, B):            # blue t-shirt (and jeans, which never meet the arm/head regions)
    return (B > R + 30)
def apron(R, G, B):
    return np.zeros(R.shape, bool)
def jaw(x):
    y = np.full(x.shape, 332.0)
    m = (x >= 468) & (x <= 545)
    y[m] = 318 - (x[m] - 475) * 0.43
    return y
def arms(X, Y):
    far = ((Y >= 385) & (Y < 585) & (X < 392 - (Y - 385) * 0.03)) | ((Y >= 585) & (Y < 690) & (X < 388)) | ((Y >= 690) & (Y < 960) & (X < 352))
    near = ((Y >= 375) & (Y < 700) & (X > 598)) | ((Y >= 700) & (Y < 960) & (X > 640))
    return far, near
def shoe(Y, LUM):
    return (Y >= 1394) | ((Y >= 1380) & (LUM > 170))
def legpix(Y, dark):
    return Y >= 790
def paints(add_paint, disc, poly, X, Y, C):
    add_paint("neck", poly([(468, 262), (548, 262), (552, 385), (464, 385)]), C["NECK"])
    add_paint("pelvis", poly([(390, 720), (605, 720), (615, 880), (380, 880)]), C["TROU"])
    add_paint("thigh_far", poly([(380, 760), (490, 760), (488, 820), (378, 820)]), C["TROU"])
    add_paint("thigh_near", poly([(500, 760), (612, 760), (614, 820), (502, 820)]), C["TROU"])
    add_paint("foot_far", (Y >= 1362) & (Y < 1394) & (X >= 365) & (X <= 455), C["SHOE"])
    add_paint("foot_near", (Y >= 1362) & (Y < 1394) & (X >= 570) & (X <= 660), C["SHOE"])

EYE_BOX = (398, 145, 522, 222)
MOUTH_BOX = (425, 255, 495, 290)
NOSE_X = (428, 462)
FACE_SHEET = "expressions.png"
FACE_BROAD = (95, 200, 60, 230)
CELLS = {"neutral": (0, 0), "eager": (0, 1), "confused": (0, 2), "concentrating": (1, 0), "nervous": (1, 1),
         "proud": (1, 2), "speaking": (2, 0), "surprised": (2, 1), "closed": (2, 2)}
HAND_SHEET = "hands.png"
HAND_GRID = (2, 4)
HAND_CELLS = {("far", "relaxed"): (0, 0), ("far", "point"): (0, 1), ("far", "tap"): (0, 2), ("far", "grip"): (0, 3),
              ("near", "relaxed"): (1, 0), ("near", "point"): (1, 1), ("near", "tap"): (1, 2), ("near", "grip"): (1, 3)}
