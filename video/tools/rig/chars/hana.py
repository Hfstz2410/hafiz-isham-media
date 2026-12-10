"""Hana: cut config (source drawn facing screen-left, 1086x1448)."""
import numpy as np
SOURCE = "rig_pose.png"
J = {
    "root": (520, 700), "waist": (520, 597), "neck_base": (530, 350), "head": (528, 314),
    "shoulder_far": (404, 430), "shoulder_near": (628, 412),
    "elbow_far": (362, 590), "elbow_near": (692, 590),
    "wrist_far": (293, 765), "wrist_near": (750, 745),
    "hip_far": (450, 790), "hip_near": (592, 790),
    "knee_far": (448, 1060), "knee_near": (596, 1060),
    "ankle_far": (448, 1322), "ankle_near": (623, 1322),
}
RS, RK, ELBOW_R, WRIST_R = 22, 50, 26, 20
HEAD_MAX_Y, NECK_CUT, NECK_X = 345, 348, (480, 575)
CUFF_Y, TORSO_CUT, LEG_X = 625, 600, 520

def cloth(R, G, B):          # grey-slate shirt
    return (B > R + 5) & (R < 160) & (B > 90)

def jaw(x):
    y = np.full(x.shape, 338.0)
    m = (x >= 470) & (x <= 562)
    y[m] = 326 - (x[m] - 480) * 0.36
    return y

def arms(X, Y):
    seam_far = 442 + (Y - 385) * (428 - 442) / 160.0
    seam_near = 600 + (Y - 372) * (620 - 600) / 138.0
    far = ((Y >= 380) & (Y < 545) & (X < seam_far)) | ((Y >= 545) & (Y < 640) & (X < 428)) | \
          ((Y >= 640) & (Y < 700) & (X < 395)) | ((Y >= 700) & (Y < 760) & (X < 380)) | ((Y >= 760) & (Y < 940) & (X < 350))
    near = ((Y >= 368) & (Y < 510) & (X > seam_near)) | ((Y >= 510) & (Y < 650) & (X > 621)) | ((Y >= 650) & (Y < 940) & (X > 672))
    return far, near

def shoe(Y, LUM):
    return (Y >= 1330) | ((Y >= 1312) & (LUM < 52))

def legpix(Y, dark):
    return (Y >= 985) | (dark & (Y >= 640))

def paints(add_paint, disc, poly, X, Y, C):
    add_paint("neck", poly([(482, 262), (566, 262), (570, 372), (478, 372)]), C["NECK"])
    add_paint("pelvis", poly([(410, 600), (630, 600), (650, 840), (400, 840)]), C["TROU"])
    add_paint("thigh_far", poly([(400, 770), (510, 770), (500, 1000), (396, 1000)]), C["TROU"])
    add_paint("thigh_near", poly([(530, 770), (650, 770), (655, 1000), (540, 1000)]), C["TROU"])
    add_paint("foot_far", (Y >= 1296) & (Y < 1330) & (X >= 400) & (X <= 498), C["SHOE"])
    add_paint("foot_near", (Y >= 1296) & (Y < 1330) & (X >= 575) & (X <= 672), C["SHOE"])

# face (model coords) and expression sheet layout (3x3, 418 px cells)
EYE_BOX = (428, 165, 556, 240)
MOUTH_BOX = (452, 268, 522, 300)
NOSE_X = (455, 492)
FACE_SHEET = "expressions.png"
CELLS = {"neutral": (0, 0), "focus": (0, 1), "surprised": (0, 2), "shy_smile": (1, 0), "smile": (1, 1),
         "unsure": (1, 2), "speaking": (2, 0), "relieved": (2, 1), "closed": (2, 2)}
FACE_BROAD = (160, 300, 40, 200)   # crop rows/cols where only eyes are dark (below the fringe)
HAND_SHEET = "hands.png"
HAND_GRID = (2, 4)   # rows, cols. Row 0 = her right hand (far), row 1 = her left hand (near)
HAND_CELLS = {("far", "relaxed"): (0, 0), ("far", "grip"): (0, 1), ("far", "open"): (0, 2), ("far", "pinch"): (0, 3),
              ("near", "relaxed"): (1, 0), ("near", "grip"): (1, 1), ("near", "open"): (1, 2), ("near", "pinch"): (1, 3)}

def apron(R, G, B):          # beige apron (kept out of the arms)
    return (R > 190) & (R - B > 35) & (R - G < 40)
TORSO_EXT_X = (432, 618)   # body width under the waistband (keeps the extension off the cuffs)
