# Project manual and interview guide

**Computer Vision-Based Injury Risk Assessment Platform for Sports Players (cricket fast bowling)**

Written 2026-12-02 from the code and the measured results of this project. It is written in plain words. Where something was not built or not
measured, it says so. Say the same in your interview.

**If you have only one evening:** read sections 1, 2, 4 and 5, then section 12 (questions and answers) and section 15 (one-page sheet). Run the
app once yourself (section 3). That is about two to three hours.

## 1. The project in 60 seconds

Practise saying this aloud:

> "Fast bowlers get a lot of overuse injuries, and laboratory motion capture is not available to most players. My project asks how much we can
> learn about a bowler's technique from an ordinary video. The app finds the bowler's body points in every frame, finds the moments the back
> foot lands, the front foot lands and the ball is released, measures a few things such as sideways trunk lean, and compares them with values
> from published studies and with 183 other deliveries. It shows a low, moderate or high technique pattern on a 3D body, and a two-week starter
> exercise routine. Everything runs on my laptop. It is not a diagnosis and does not predict injury, because my data has no injury records. My
> main finding is a limit: from 30 frames-per-second video behind the bowler, the timing of events is too coarse for confident results."

## 2. What it is, in plain words

**The problem.** A fast bowler repeats a violent movement hundreds of times. Some ways of moving are linked, in studies, with injuries such as
stress fractures of the lower back. Checking technique properly needs an expensive laboratory.

**The idea.** Use a normal video and computer vision (software that "looks" at pictures) to measure parts of the technique.

**Think of it like this.** It is like a mirror with a ruler, not like a doctor. It can say "your trunk leans more than most bowlers in this
sample". It cannot say "you will get hurt".

| It does | It does not |
|---|---|
| Find the body in a video | Diagnose anything |
| Find three key moments of each delivery | Predict injury or give a chance of injury |
| Measure a few technique values | Measure forces on the body |
| Show low, moderate or high per body region | Replace a coach or physiotherapist |
| Link a pattern to injury types named in studies | Prove those injuries will happen |
| Suggest a starter exercise routine | Prove the exercises prevent injury |

**Who it is for.** Possible future users are coaches and physiotherapists. It has not been tested with any user.

## 3. How to use the app

### 3.1 Start it

Open PowerShell and run these two lines, one at a time:

> cd "D:\project\injury prediction\cricket-injury-risk"

> .\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py

Then open **http://localhost:8501** in the browser. The first load can take more than a minute. Open the Ollama program too, if you want the AI to
write the explanation (without it the app uses a fixed text).

### 3.2 Fill the form

| Field | What to put | Why it matters |
|---|---|---|
| Camera view | back, side or front | Decides which things can be measured. Use **back** for your clips |
| Bowling arm | right or left | Decides which wrist and which leg the software follows. A wrong choice gives wrong results |
| Bowler label | any short code | No real names needed |
| Video | MP4, MOV or M4V, up to 10 minutes | One bowler, whole body visible. Short single-delivery clips work best |
| Pain and injury history | choose one answer | If "Yes", no exercise plan is given |
| Consent box | tick it | You confirm you may use the video |

Press **Analyse video**. A short clip took 2 to 9 seconds in testing.

### 3.3 Read the result

1. **Your video and the 3D body.** Your video plays beside a grey 3D figure that copies the pose found in it. Orange is the bowling arm, green
   the other arm, yellow the legs, blue the spine. Use 0.25x for slow motion, the buttons "Back foot lands", "Front foot lands" and "Release" to
   jump, and drag the figure to turn it.
2. **Where the pattern sits on the body.** A still 3D figure coloured by level. It is a generic figure, not your bowler's pose.
3. **Indicative score (0 to 100).** An ordering inside this project. It is **not** a percentage chance.
4. **Overall level and Confidence.** Confidence is almost always **LOW** with 30 FPS video. That is deliberate honesty.
5. **Region lines.** Lower back and front leg. From a back view the front leg says "not assessed".
6. **Injury types.** Shown only for moderate or high, worded as patterns "some studies link with" them.
7. **Expandable boxes.** The measured values, each delivery, change across the clip, one measure plotted, and warnings.

### 3.4 Plan, save, history

- **Write a 2-week plan:** 3 sessions a week for 2 weeks. A warning lists that no coach or physiotherapist has reviewed the exercises.
- **Save this session:** stores the result (not the video) on the laptop.
- **History** (left side): open or delete saved sessions.
- **Try a simulated bowler:** shows how the screens work with made-up movement. The app labels it as not a real assessment. This is your backup if
  a video fails during the interview.

### 3.5 If something goes wrong

| Message | Meaning | What to do |
|---|---|---|
| "Choose a video, answer the pain question and tick the box first" | Form incomplete | Complete it |
| "no deliveries found" | The bowling arm never went clearly overhead | Check the bowling arm choice and use a clearer clip |
| "Windows is blocking a file ..." (WinError 4551) | Windows security blocked the pose library | Wait and retry, or restart the laptop |
| Plan says "no model: fixed text" | Ollama is not running | Start Ollama and press the button again |
| 3D body says "No 3D pose here" | Long video, outside the analysed parts | Use the delivery buttons |

## 4. How it works, step by step

![Workflow](diagrams/workflow.png)

### Step 1. Input and safety questions

The app will not start until there is a video, a pain answer and consent.

### Step 2. Preparing the video

A video is many still pictures (**frames**) shown quickly. These clips have 30 frames per second (**FPS**), so one frame is 33 milliseconds. A
tool called **ffmpeg** checks the length and, if needed, converts the file to a standard upright MP4.

### Step 3. Finding the body (pose estimation)

**MediaPipe** is a ready-made, pre-trained model from Google. For each frame it marks **33 points** on the body (shoulders, hips, knees, ankles,
wrists and so on), each with a "how sure am I" value. It also estimates a rough 3D position. I did **not** train this model. It follows only one
person per video.

### Step 4. Cleaning the signal

The points jitter from frame to frame. The app: (a) throws away leg and trunk points the model is unsure of (below 0.5), (b) fills gaps shorter
than 0.15 s, (c) smooths with a **Butterworth low-pass filter** at 10 Hz, which keeps real movement and removes fast shaking. It runs forwards and
backwards so that nothing is shifted in time.

### Step 5. Finding deliveries and the three key moments

- **Release:** the bowling wrist is high above the shoulders; the highest point is taken as release.
- **Front-foot contact:** the front foot was moving fast and then almost stops.
- **Back-foot contact:** the same for the back foot, just before that.
- The broadcast camera moves, so a planted foot still "moves" in the picture. For short clips the app measures how the background moved and
  subtracts it.
- Videos over 20 s are scanned quickly first, then only the parts around each delivery are studied. This misses deliveries (section 10).

### Step 6. Measuring technique

All angles are measured **in the flat picture** (2D), except one estimate from the model's 3D points.

| Measure | Plain meaning | Used for the level? |
|---|---|---|
| Trunk lean at front-foot contact | How far the body tips sideways, away from the bowling arm, when the front foot lands | Yes |
| Trunk lean at release | The same at ball release | Yes |
| Shoulder rotation (2D) | How much the shoulders appear to turn between the two landings, judged from how wide they look | Yes, counts less |
| Shoulder rotation (3D estimate) | The same from the model's 3D points | Yes, counts less |
| Time from back foot to front foot, and front foot to release | Rhythm | No, shown only |
| Front-knee angle, forward lean, stride length | Need a **side** view | Not available from behind |

With several deliveries the middle value (**median**) is used.

### Step 7. Comparing and scoring

Each measure becomes low, moderate or high in one of two ways:

- **Study band:** a range taken from published studies. Shoulder rotation: below 30 degrees low, 30 to 40 moderate, 40 or more high. Release lean:
  below 40 low, 40 to 48 moderate, 48 or more high.
- **Relative:** where no study range fits, it is ranked against this project's 183 deliveries. Below the 50th percentile is low, 50th to 80th
  moderate, above the 80th high. A **percentile** means "higher than this share of the others".

The rules live in two readable text files, `evidence/thresholds.yaml` and `evidence/regions.yaml`, not hidden in a model.

**Injury types by region** (shown as linked in studies): *lower back:* lumbar bone stress injury, disc degeneration, side strain. *Front leg:*
hamstring strain (linked mainly to run-up sprinting and workload), posterior ankle impingement, front-knee pain, shin or foot bone stress injury.

### Step 8. Showing the result

The 3D figures are drawn in the browser with **Three.js**, a free 3D graphics library.

### Step 9. The coach (starter routine)

1. **Code** chooses the exercises from a list of 18, with fixed rules: a warm-up first, then exercises for each flagged region, about 5 per
   session, with harder ones held back until week 2.
2. **Search (RAG):** short evidence cards that match the flagged region are found in a search database (**ChromaDB**).
3. **The AI** (**Llama 3.1 8B**, running locally through **Ollama**) writes only a one-line summary, one sentence per flagged region and cautions.
   It is given levels, not numbers.
4. **Code checks the text:** no angles or percentages, no words such as "prevent" or "guarantee", only allowed card references.
5. If it fails three times, a fixed text is used.

**Why built this way:** language models can make things up. So the AI never chooses an exercise or a dose.

### Step 10. Saving

Results are stored in a small database file (**SQLite**).

## 5. A worked example of the score

Learn this. Interviewers like "how is the number calculated?". The values below are an example, computed with the app's real rules.

| Measure | Example value | How judged | Level | Points | Weight |
|---|---|---|---|---|---|
| Lean at front-foot contact | 25 degrees | relative (above 19.6, the 80th percentile) | high | 2 | 0.6 |
| Lean at release | 30 degrees | study band (below 40) | low | 0 | 0.6 |
| Shoulder rotation 2D | 35 degrees | study band (30 to 40) | moderate | 1 | 0.2 |
| Shoulder rotation 3D | 20 degrees | relative (below 25, the middle) | low | 0 | 0.2 |

- **Points:** low = 0, moderate = 1, high = 2.
- **Weights:** a directly measured value counts 0.6; a rougher estimate counts 0.2. These weights are a design choice of this project.
- **Region index** = (sum of weight x points) / (the largest possible) = (1.2 + 0 + 0.2 + 0) / 3.2 = **0.44**.
- Below 0.33 is low, below 0.67 moderate, otherwise high. So lower back = **moderate**.
- **Score** = highest region index x 100, rounded to the nearest 5 = **45**.
- **Confidence = low** (video below 50 FPS).
- A region cannot be "high" if only the weaker estimates are high.

Confidence is low if any of these is true: fewer than 3 measures scored, frame rate below 50, fewer than 5 deliveries, half or more of the levels
only relative, or half or more close to a band edge. It is never higher than "medium".

## 6. Architecture

![Architecture](diagrams/architecture.png)

**In one sentence:** a browser screen (Streamlit) calls my Python library, which uses ready-made tools and local AI models, and reads its rules and
evidence from files on the same laptop.

**Why this design:** privacy (videos never leave the laptop), no running costs, readable rules, and each part can be tested alone.

**It is not** a cloud system. There is no server, no login, no FastAPI, no PostgreSQL, no GPT.

### 6.1 Folder map

| Folder or file | What is inside |
|---|---|
| `app/streamlit_app.py` | The screens |
| `src/bowlrisk/analyse.py` | The one function that runs video in, assessment out |
| `src/bowlrisk/ingest` | Reading and converting video, camera movement |
| `src/bowlrisk/pose` | MediaPipe and YOLO runners, model comparison |
| `src/bowlrisk/signal` | Cleaning, filter, angle maths |
| `src/bowlrisk/events` | Deliveries and key moments |
| `src/bowlrisk/metrics` | Technique measures |
| `src/bowlrisk/risk` | Levels, score, change over a set |
| `src/bowlrisk/rag`, `coach` | Card search, routine, AI text and checks |
| `src/bowlrisk/app` | 3D data and drawing, heat map, database |
| `evidence/` | Rules, 54 cards, 18 exercises, sources |
| `scripts/` | The study runs that produced the results |
| `tests/` | Automatic tests |
| `reports/` | Results, limitations, this manual |
| `DECISIONS.md`, `LOG.md` | Why each choice was made, and the diary |

## 7. Technologies, and why each one

| Technology | What it is | Why used here |
|---|---|---|
| Python 3.11 | Programming language | Has all the video and data libraries |
| MediaPipe Pose Landmarker (full) | Pre-trained body-point model | Chosen by comparison; gives heel, toe and 3D points; runs on the processor |
| YOLOv8 pose | Another body-point model | Used only in the comparison |
| OpenCV, ffmpeg | Video tools | Reading, converting, camera movement |
| NumPy, SciPy, pandas | Maths and tables | Filtering and measures |
| Streamlit | Makes web screens from Python | Quick to build, no separate website code |
| Three.js | 3D graphics in the browser | The 3D figures |
| Plotly | Charts | Backup body chart |
| Ollama + llama3.1:8b | Runs a language model on the laptop | No data sent out, no fee |
| nomic-embed-text | Turns text into numbers | So that similar meanings can be searched |
| ChromaDB | Search database for those numbers | Finds matching evidence cards |
| SQLite | Small database in one file | Saving sessions |
| pytest | Testing tool | Checking the code |

**Hardware:** Windows 11 laptop, Intel i5-12500H, NVIDIA RTX 4060 (8 GB). The app's pose step runs on the processor; the graphics card is used by
the YOLO comparison and the language model.

## 8. Data and knowledge

- **Videos:** a public Kaggle set, "cricket-bowling-video-dataset" by Raiyan Sayeed. 259 clips, 50 bowlers, filmed from behind, 30 FPS, 0.5 to 3.5
  seconds, one delivery each. Used privately for study; not shared.
- **Used:** 183 clips of 36 pace and medium-pace bowlers (39 left-arm, 144 right-arm clips). 76 spin clips were left out because the project is
  about fast bowling.
- **Bowling arm and bowling type** came from public knowledge, not from the dataset.
- **Evidence:** a set of 300 papers summarised into 54 short cards, plus 18 exercises. An AI assistant helped build this. Do not say you read all
  300 unless you did.
- **Injury records:** **none.** This is the most important fact about the data.

## 9. How it was tested, and the results

| Question | Result | In plain words |
|---|---|---|
| Which body-point model? | MediaPipe full, PCK@0.2 = 0.71 on 35 labelled frames (YOLOv8x also 0.71) | About 71 of 100 points were close enough to the hand label. It was a tie |
| Is the trunk lean accurate? | Median error 3.3 degrees | Usable |
| Is the knee angle from behind accurate? | Error 12 to 16 degrees | Not usable |
| Are the key moments found correctly? | Off by 2.3 to 2.8 frames on average (67 to 100 ms); about half within 2 frames | Below the target |
| Does that timing error matter? | It moves the measures about as much as bowlers differ from each other | The biggest weakness |
| How did 183 deliveries score? | 122 low, 30 moderate, 17 high, 14 not assessed | All "high" came from the relative lean |
| Same clip twice? | Same level and score in 24 of 24 re-runs | Repeatable |
| Does the card search work? | Right card in the top 3 for 13 of 13 test questions | A small test |
| Does the AI text pass the checks? | 67 plans: 57 first time, all 67 within 3 tries | Passes the checks; not proof the advice is good |
| Do the code tests pass? | 209 of 209 on this laptop (205 of 205 in the earlier fresh installation); 93% of code run by tests | The code behaves as written |
| Long videos? | 4 of 6 deliveries found on a joined-up test video | Weak |

**PCK@0.2** means: a point counts as correct if it is within 0.2 of the torso length from the hand-marked point.

The 35 frames were labelled by an AI assistant and checked by an AI. **No person has checked them.**

## 10. Limitations (say these before they ask)

1. No injury records, so nothing was tested against injuries.
2. Only back-view, 30 FPS, single-delivery clips from one source.
3. Event timing is coarse, so most levels sit inside the error margin.
4. Angles are 2D from a picture; most study values are 3D from laboratories, and studies disagree.
5. Front leg cannot be assessed from behind.
6. Not validated for women, juniors or club bowlers. Shoulder injuries are not covered.
7. No coach or physiotherapist has reviewed the rules or exercises.
8. Long videos miss deliveries.
9. The 3D figure is an estimate from one camera, not a measurement.
10. Uploaded videos are not sent to the internet. The working copy is deleted after the analysis, but one copy for playback stays until a
    later analysis removes it (after a day or more).

## 11. What was planned and what was built

Your synopsis and August report describe a larger plan. Be ready to explain the difference.

| Planned | Built instead | Why |
|---|---|---|
| XGBoost injury risk model | Readable rules and a score | No labels or injury records to train or test a model |
| Ground reaction force | A rough load index, then rejected | Not possible from 30 FPS video (36% of values were impossible) |
| Fatigue alerts | First-versus-last comparison of deliveries | Single-delivery clips; change is not proof of tiredness |
| Compare with professionals using DTW | DTW finds similar deliveries in the study; not in the app | No reference library |
| GPT-4o, cloud database | Local Llama 3.1 and ChromaDB | Privacy and no cost |
| FastAPI, Docker, AWS | Local Streamlit app | One user, one laptop |

**DTW (dynamic time warping)** compares two movements even if one is slightly faster. **XGBoost** is a machine-learning method that learns from
labelled examples.

In the app, the change-across-the-clip table compares the first 6 with the last 6 deliveries, so it needs at least 12. The study on the dataset
used 2 against 2 because each bowler had only 2 to 6 clips.

## 12. Interview questions and answers

**About the project**

**Q. Why this topic?** Answer from your own experience. The factual part: fast bowlers have many overuse injuries and laboratory analysis is out of
reach for most.

**Q. What is new in it?** One local pipeline from video to an explained result, with honest confidence, readable rules and a measured account of
where single-camera video fails. Do not claim nothing like it exists; that was not searched properly.

**Q. Is this machine learning if you did not train a model?** It uses pre-trained deep learning models for pose, text embedding and language. The
scoring is rule-based because there was nothing to train it on. Data science here is the measurement, the signal processing and the evaluation.

**About the method**

**Q. Why MediaPipe and not YOLO?** On accuracy they tied (0.71). MediaPipe was chosen by the fixed rule because it has heel and toe points, gives 3D
estimates and was faster here.

**Q. Why a Butterworth filter, and why 10 Hz?** It removes jitter without shifting events when run both ways. The first plan gave 6 Hz, but plots
showed it flattened the foot landing, and 10 Hz did not.

**Q. How do you detect release?** The highest position of the bowling wrist around the moment the arm is clearly overhead.

**Q. How do you detect foot landing?** The foot's speed peaks and then drops to a small share of that peak, after removing camera movement.

**Q. What if the camera moves?** The background movement is estimated by tracking points outside the bowler (optical flow) and subtracted, for
short clips only.

**Q. How is the score calculated?** Use section 5.

**Q. Where do the thresholds come from?** From published studies where one fits my way of measuring; otherwise ranked against my 183 deliveries.
Each is written in a file with its source. They are not validated.

**Q. What is RAG?** Retrieval-augmented generation: first search trusted text, then let the language model write using only that text.

**Q. How do you stop the AI making things up?** It never chooses exercises or doses, it sees no numbers, code rejects bad wording and wrong
references, and there is a fixed-text fallback. This reduces the risk; it does not remove it.

**Hard questions**

**Q. Can it predict injury?** No. There are no injury records in the data.

**Q. Then what use is it?** It shows what can and cannot be measured from ordinary video, and what footage a real study would need.

**Q. How accurate is it?** Do not give one number. Pose 0.71 PCK@0.2; trunk lean about 3 degrees; events off by 67 to 100 ms; overall levels not
validated.

**Q. Who labelled your test frames?** An AI assistant, with an AI second check. No person has checked them. It is a weakness.

**Q. Did an expert approve it?** No qualified human reviewed the rules or exercises. The app says so on screen.

**Q. Is a score of 80 a big risk?** No. It means the technique is unusual in this sample.

**Q. Why is confidence always low?** 30 FPS, few deliveries and many relative or borderline values. Showing high confidence would be false.

**Q. What would you do next?** Side-on and rear cameras at 100 to 120 FPS, 5 to 10 bowlers with consent, human labels, expert ratings, and
injury follow-up over a season.

**Q. What about ethics and privacy?** Consent box, everything local, pain screening with referral, no diagnosis wording, private use of the
footage.

**About your own work**

**Q. Did you write all the code yourself?** Answer truthfully. This project was built with an AI coding assistant (Claude Code), which wrote code,
ran experiments, made the pose labels and drafted text. If your guide and university allow it, you can say: *"I used an AI coding assistant for
much of the implementation. I directed the work and made decisions, and here is how the system works."* Then explain it. Do not claim you wrote
it by hand.

**Q. What was your part, and your team mate's?** The report names two authors. Agree with George before the interview and say what each of you
really did. This manual cannot know that.

**Q. What was the hardest problem?** Pick one you can explain. Good, true examples: the moving camera made planted feet look like they moved; the
app re-encoding a video changed some results (20 of 24 matched, then 24 of 24 after the fix); the AI wrote numbers and unsafe wording until the
design was changed.

## 13. Demonstration plan

**Tonight:** start the app, analyse two or three clips, note which gives a moderate result and which a low one, write one plan, save it. Take
screenshots as a backup, or record the screen (Windows key + G). Keep the recording private.

**Tomorrow:** restart the laptop, then start Ollama and the app **before** you go in. Run one clip once to warm it up.

1. Show the warnings on the first screen.
2. Upload your prepared clip, answer the pain question, tick consent, analyse.
3. Play the video beside the 3D body in slow motion; press Release.
4. Show the heat map, score, confidence and the "linked in studies" line.
5. Write the plan; point to the unreviewed warning.
6. Say two limitations yourself.

**If a video fails:** press **Try a simulated bowler** and say clearly that it is simulated.

## 14. Glossary

| Word | Meaning |
|---|---|
| Frame, FPS | One still picture of a video; pictures per second |
| Computer vision | Software that gets information from images |
| Pose estimation | Finding body points in an image |
| Keypoint or landmark | One body point |
| Model (pre-trained) | A program that already learned from many examples |
| Delivery | One ball bowled |
| Back-foot / front-foot contact | The moment that foot lands |
| Release | The moment the ball leaves the hand |
| Lateral trunk lean | Tipping the body sideways |
| Counter-rotation | Shoulders turning back the other way during the delivery stride |
| Lumbar | Lower back |
| Stress fracture | A small crack in bone from repeated load |
| Filter (low-pass) | Removes fast jitter and keeps slower real movement |
| Median | The middle value |
| Percentile | The share of values below a given value |
| Threshold or band | A cut-off range |
| PCK | Percentage of Correct Keypoints |
| LLM | Large language model, an AI that writes text |
| RAG | Search first, then write from what was found |
| Embedding | Text turned into a list of numbers that captures meaning |
| Hallucination | An AI stating something made up |
| Local | Runs on your own computer |

## 15. One-page sheet for the morning

**One line:** video in, technique pattern out; not a diagnosis, not a prediction.

**Flow:** video, 33 body points, smooth, find 3 moments, measure, compare, level and score, 3D view, starter routine, save.

**Architecture:** browser, Streamlit, `bowlrisk` library, local tools and AI, files.

| Number | Value |
|---|---|
| Clips used / bowlers | 183 / 36 (from 259 / 50) |
| Frame rate | 30 FPS (33 ms per frame) |
| Body points | 33 |
| Filter | Butterworth, 4th order, 10 Hz |
| Pose comparison | PCK@0.2 = 0.71, 35 frames |
| Trunk lean error | 3.3 degrees (median) |
| Event error | 2.3 to 2.8 frames (67 to 100 ms) |
| Results of 183 | 122 low, 30 moderate, 17 high, 14 not assessed |
| Evidence | 300 papers, 54 cards, 18 exercises |
| Plan audit | 57 of 67 first try; 67 of 67 within 3 |
| Tests | 209 pass, 93% coverage |

**Three sentences that keep you safe:**

- "It is an indicative technique pattern, not a diagnosis."
- "I did not measure that."
- "That is a limitation, and here is how I would test it."
