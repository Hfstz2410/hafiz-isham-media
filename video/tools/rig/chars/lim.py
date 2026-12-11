"""Mr. Lim: cut config (source drawn facing screen-left, 1086x1448). Long sleeves -> geometric elbow split."""
import numpy as np
SOURCE = "rig_pose.png"
J = {
    "root": (530, 735), "waist": (528, 700), "neck_base": (540, 335), "head": (540, 292),
    "shoulder_far": (390, 420), "shoulder_near": (668, 408),
    "elbow_far": (345, 570), "elbow_near": (716, 568),
    "wrist_far": (304, 728), "wrist_near": (767, 745),
    "hip_far": (460, 780), "hip_near": (592, 780),
    "knee_far": (456, 1045), "knee_near": (613, 1045),
    "ankle_far": (450, 1300), "ankle_near": (637, 1300),
}
RS, RK, RE, ELBOW_R, WRIST_R = 22, 50, 28, 28, 19
SKIN_ELBOW = True
HEAD_MAX_Y, NECK_CUT, NECK_X = 312, 334, (486, 604)
CUFF_Y, TORSO_CUT, LEG_X = 700, 700, 530
TORSO_EXT_X = (412, 644)

def cloth(R, G, B):            # charcoal vest
    return (np.abs(R - B) < 18) & (R < 95) & (R > 45)
def apron(R, G, B):
    return np.zeros(R.shape, bool)
def jaw(x):
    y = np.full(x.shape, 300.0)
    m = (x >= 470) & (x <= 600)
    y[m] = 297 - (x[m] - 500).clip(0) * 0.5
    return y
def arms(X, Y):
    far = ((Y >= 355) & (Y < 575) & (X < 414)) | ((Y >= 575) & (Y < 900) & (X < 403))
    near = ((Y >= 350) & (Y < 700) & (X > 644)) | ((Y >= 700) & (Y < 900) & (X > 700))
    return far, near
def shoe(Y, LUM):
    return Y >= 1302
def legpix(Y, dark):
    return Y >= 742
def paints(add_paint, disc, poly, X, Y, C):
    add_paint("neck", poly([(490, 250), (600, 250), (602, 350), (488, 350)]), C["NECK"])
    add_paint("pelvis", poly([(405, 700), (650, 700), (655, 820), (400, 820)]), C["TROU"])
    add_paint("thigh_far", poly([(402, 715), (526, 715), (526, 770), (402, 770)]), C["TROU"])
    add_paint("thigh_near", poly([(534, 715), (654, 715), (654, 770), (534, 770)]), C["TROU"])
    add_paint("foot_far", (Y >= 1278) & (Y < 1302) & (X >= 402) & (X <= 503), C["SHOE"])
    add_paint("foot_near", (Y >= 1278) & (Y < 1302) & (X >= 586) & (X <= 688), C["SHOE"])

EYE_BOX = (420, 112, 604, 205)
MOUTH_BOX = (462, 226, 545, 266)
NOSE_X = (466, 506)
FACE_SHEET = "expressions.png"
FACE_BROAD = (0, 70, 40, 240)
CELLS = {"neutral": (0, 0), "knowing": (0, 1), "serious": (0, 2), "thinking": (1, 0), "wry": (1, 1),
         "concern": (1, 2), "speaking": (2, 0), "approving": (2, 1), "closed": (2, 2)}
HAND_SHEET = "hands.png"
HAND_GRID = (2, 4)
HAND_CELLS = {("far", "relaxed"): (0, 0), ("far", "open"): (0, 1), ("far", "cup"): (0, 2), ("far", "fist"): (0, 3),
              ("near", "relaxed"): (1, 0), ("near", "open"): (1, 1), ("near", "cup"): (1, 2), ("near", "fist"): (1, 3)}
HEAD_CLOTH_FROM_Y = 285   # glasses/eyes are vest-coloured; only the collar area excludes cloth
REG_SILHOUETTE = True
FACE_BROAD = (100, 190, 40, 240)   # crop coords when the origin is the top of the head
ARM_EXCLUDE_CLOTH = True
FACE_EXCLUDE_GREY = True   # grey hair is not a facial feature
