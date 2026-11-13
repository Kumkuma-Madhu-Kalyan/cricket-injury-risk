"""Hand labels for the M5 bake-off, read off the gridded crops in reports/label_work/crops/ by Claude Code
(not by the project owner) BEFORE any pose model was run. Full-frame pixel coordinates, bowler's own left/right.
A joint that was hidden or could not be placed within about 30 px is left out (skipped, not scored).
Anderson f50 is not labelled at all: the hips cannot be seen in that blurred frame.
The owner should spot-check about 10 frames (see reports/label_work/crops)."""
from pathlib import Path

from bowlrisk.pose import labels

OUT = Path(__file__).resolve().parents[1] / "data" / "labels" / "pose_gt.json"
J = ["left_shoulder", "right_shoulder", "left_hip", "right_hip", "left_knee", "right_knee", "left_ankle", "right_ankle"]
S = None
# clip, frame: ls, rs, lh, rh, lk, rk, la, ra   (None = skipped)
T = {
 ("mustafizur_rahman_delivery_06", 18): [(195,890),(345,895),(222,1104),(340,1130),(210,1350),(320,1290),(213,1560),(285,1405)],
 ("mustafizur_rahman_delivery_06", 24): [(265,965),(405,960),(240,1260),(373,1273),(245,1460),(345,1440),(275,1640),(335,1615)],
 ("mustafizur_rahman_delivery_06", 26): [(310,905),(480,1070),(267,1245),(433,1252),(250,1460),(330,1450),(285,1655),(345,1670)],
 ("josh_hazlewood_delivery_03", 12): [(426,636),(565,655),(390,1000),(490,1000),S,(488,1215),S,(470,1420)],
 ("josh_hazlewood_delivery_03", 17): [(360,707),(502,687),(436,1020),(558,1006),(455,1200),(590,1235),(472,1385),(518,1450)],
 ("josh_hazlewood_delivery_03", 20): [(365,790),(478,696),(478,1050),(626,1042),(478,1270),(590,1320),(486,1490),(575,1440)],
 ("sam_curran_delivery_06", 22): [(311,1110),(480,1086),(342,1399),(467,1405),(335,1590),(420,1540),(361,1736),(436,1649)],
 ("sam_curran_delivery_06", 27): [(322,1108),(430,1110),(325,1439),(426,1439),S,S,S,S],
 ("sam_curran_delivery_06", 30): [(322,1145),(445,1160),(237,1470),(354,1489),S,S,S,S],
 ("wahab_riaz_delivery_02", 6): [(350,745),(505,730),(413,1034),(572,1034),S,S,S,S],
 ("wahab_riaz_delivery_02", 12): [(338,848),(481,863),(283,1179),(473,1179),S,S,(330,1565),(410,1545)],
 ("wahab_riaz_delivery_02", 15): [(270,850),(440,860),(225,1180),(444,1185),S,S,S,S],
 ("chris_woakes_delivery_01", 28): [(625,830),(795,905),(630,1215),(770,1230),S,(745,1455),S,(690,1620)],
 ("chris_woakes_delivery_01", 33): [(610,945),(780,925),(670,1250),(822,1250),(690,1500),(790,1500),(690,1670),(745,1690)],
 ("chris_woakes_delivery_01", 36): [(600,1070),(770,905),(680,1250),(880,1260),(700,1520),(825,1500),(700,1735),(790,1710)],
 ("dale_steyn_delivery_01", 12): [(575,653),(760,632),(565,1127),(730,1148),S,(688,1426),S,(699,1663)],
 ("dale_steyn_delivery_01", 17): [(536,802),(747,811),(607,1293),(747,1302),S,S,(595,1760),(750,1765)],
 ("dale_steyn_delivery_01", 19): [(470,990),(690,840),(549,1425),(717,1446),(650,1630),S,(675,1820),S],
 ("shaheen_afridi_delivery_06", 15): [(420,470),(615,455),(435,860),(610,850),(378,1160),(470,1180),(366,1432),(483,1442)],
 ("shaheen_afridi_delivery_06", 20): [(482,455),(642,466),(465,960),(630,975),(445,1300),S,(500,1525),S],
 ("shaheen_afridi_delivery_06", 23): [(555,495),(700,470),(461,998),(623,968),S,S,S,S],
 ("mohammed_shami_delivery_04", 9): [(590,625),(745,680),(575,1040),(720,1040),S,(731,1264),S,(632,1433)],
 ("mohammed_shami_delivery_04", 12): [(561,691),(717,691),(620,1015),(776,1015),(665,1230),(762,1240),(687,1380),(754,1425)],
 ("mohammed_shami_delivery_04", 14): [(575,740),(696,623),(610,1086),(791,1076),(667,1246),(790,1240),(705,1378),S],
 ("dj_bravo_delivery_01", 15): [(545,700),(725,735),(525,1051),(674,1057),(606,1160),(688,1260),(588,1225),(665,1400)],
 ("dj_bravo_delivery_01", 20): [(580,730),(715,740),(532,1078),(665,1087),(590,1270),(715,1215),(625,1450),(773,1328)],
 ("dj_bravo_delivery_01", 23): [(551,764),(714,750),(586,1105),(735,1090),S,S,S,S],
 ("lasith_malinga_delivery_02", 18): [(532,796),(640,800),(564,1078),(676,1071),S,S,S,S],
 ("lasith_malinga_delivery_02", 23): [(530,825),(635,830),(540,1187),(659,1193),S,S,S,S],
 ("lasith_malinga_delivery_02", 26): [(614,901),(503,956),(628,1177),(524,1177),S,S,S,S],
 ("haris_rauf_delivery_01", 20): [(606,835),(742,835),(581,1229),(722,1229),(635,1490),(700,1490),(635,1735),(690,1745)],
 ("haris_rauf_delivery_01", 24): [(602,868),(728,868),(592,1266),(723,1266),(618,1500),(722,1405),(628,1740),(735,1575)],
 ("haris_rauf_delivery_01", 27): [(536,1023),(671,969),(609,1312),(726,1324),(635,1530),(770,1565),(648,1766),(728,1760)],
 ("james_anderson_delivery_01", 40): [(692,756),(877,764),(695,1250),(860,1215),S,S,S,S],
 ("james_anderson_delivery_01", 46): [(670,880),(830,880),(690,1218),(860,1235),S,S,S,S],
}

if __name__ == "__main__":
    OUT.unlink(missing_ok=True)
    n_j = 0
    for (clip, frame), pts in T.items():
        pd = {j: p for j, p in zip(J, pts) if p is not None}
        labels.add(OUT, clip, frame, "back", pd)
        n_j += len(pd)
    print(f"{len(T)} frames, {len({c for c, _ in T})} clips, {n_j} joints -> {OUT}")
