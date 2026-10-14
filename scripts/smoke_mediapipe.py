import pathlib, urllib.request
import mediapipe as mp

URL = ("https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
       "pose_landmarker_heavy/float16/latest/pose_landmarker_heavy.task")
MODEL = pathlib.Path("models/pose_landmarker_heavy.task")
if not MODEL.exists():
    MODEL.parent.mkdir(exist_ok=True)
    urllib.request.urlretrieve(URL, MODEL)

opts = mp.tasks.vision.PoseLandmarkerOptions(
    base_options=mp.tasks.BaseOptions(model_asset_path=str(MODEL)),
    running_mode=mp.tasks.vision.RunningMode.IMAGE)
with mp.tasks.vision.PoseLandmarker.create_from_options(opts) as landmarker:
    result = landmarker.detect(mp.Image.create_from_file("person.jpg"))
    print(len(result.pose_landmarks[0]), "image landmarks;",
          len(result.pose_world_landmarks[0]), "world landmarks")