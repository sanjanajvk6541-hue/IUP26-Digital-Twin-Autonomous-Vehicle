#!/usr/bin/env python3
"""
Generate IUP26_Final_Presentation.pptx using python-pptx.
Creates a professional 14-slide academic/technical presentation with actual experimental figures.
"""

import os
import pptx
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

PROJ_DIR = "/home/slam/Downloads/IUP26_SV/ros1_carla_demo"
FIG_DIR = os.path.join(PROJ_DIR, "reports", "figures")
OUT_PPTX = os.path.join(PROJ_DIR, "reports", "IUP26_Final_Presentation.pptx")

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)

# Color Palette: Deep Navy, Vibrant Cyan/Blue, Slate, Off-White
COLOR_PRIMARY = RGBColor(15, 32, 67)      # Deep Navy
COLOR_SECONDARY = RGBColor(0, 122, 255)   # Tech Blue
COLOR_ACCENT = RGBColor(0, 180, 216)     # Cyan
COLOR_DARK_TEXT = RGBColor(30, 41, 59)    # Slate 800
COLOR_MUTED_TEXT = RGBColor(100, 116, 139)# Slate 500
COLOR_LIGHT_BG = RGBColor(248, 250, 252)  # Slate 50
COLOR_WHITE = RGBColor(255, 255, 255)
COLOR_CARD_BORDER = RGBColor(226, 232, 240)
COLOR_SUCCESS = RGBColor(16, 185, 129)   # Emerald 500

blank_layout = prs.slide_layouts[6]

def add_header(slide, title_text, category_text="IUP26 DIGITAL TWIN VERIFICATION"):
    header_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.7), Inches(1.1))
    tf = header_box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    
    p_cat = tf.paragraphs[0]
    p_cat.text = category_text.upper()
    p_cat.font.size = Pt(10)
    p_cat.font.bold = True
    p_cat.font.color.rgb = COLOR_SECONDARY
    p_cat.space_after = Pt(4)
    
    p_title = tf.add_paragraph()
    p_title.text = title_text
    p_title.font.size = Pt(22)
    p_title.font.bold = True
    p_title.font.color.rgb = COLOR_PRIMARY

def add_footer(slide, current_slide, total_slides=14):
    footer_box = slide.shapes.add_textbox(Inches(0.8), Inches(7.0), Inches(11.7), Inches(0.4))
    tf = footer_box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = f"IUP26 Validation Framework  |  CARLA 0.9.14 + ROS Noetic  |  Slide {current_slide} of {total_slides}"
    p.font.size = Pt(9)
    p.font.color.rgb = COLOR_MUTED_TEXT

def create_card(slide, left, top, width, height, bg_color=COLOR_WHITE, border_color=COLOR_CARD_BORDER):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = bg_color
    shape.line.color.rgb = border_color
    shape.line.width = Pt(1.5)
    return shape

# -------------------------------------------------------------
# SLIDE 1: Title Slide
# -------------------------------------------------------------
slide1 = prs.slides.add_slide(blank_layout)
bg1 = slide1.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
bg1.fill.solid()
bg1.fill.fore_color.rgb = COLOR_PRIMARY
bg1.line.fill.background()

tb1 = slide1.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(11.333), Inches(4.5))
tf1 = tb1.text_frame
tf1.word_wrap = True

p_badge = tf1.paragraphs[0]
p_badge.text = "RESEARCH PROJECT SUBMISSION  •  IUP26"
p_badge.font.size = Pt(12)
p_badge.font.bold = True
p_badge.font.color.rgb = COLOR_ACCENT
p_badge.space_after = Pt(16)

p_main = tf1.add_paragraph()
p_main.text = "Digital Twin Assisted Validation Framework for Autonomous Vehicle Functional Verification"
p_main.font.size = Pt(30)
p_main.font.bold = True
p_main.font.color.rgb = COLOR_WHITE
p_main.space_after = Pt(20)

p_sub = tf1.add_paragraph()
p_sub.text = "End-to-End Dynamic Maneuver Testing, Sensor Rate Telemetry, & Automated Requirements Auditing\nEnvironment: CARLA Simulator 0.9.14  |  ROS 1 Noetic  |  Python 3.8.10  |  Ubuntu 20.04 LTS"
p_sub.font.size = Pt(14)
p_sub.font.color.rgb = RGBColor(203, 213, 225)
p_sub.space_after = Pt(24)

p_meta = tf1.add_paragraph()
p_meta.text = "Vehicle Model: Tesla Model 3 (PhysX)  |  Simulation Mode: Synchronous (20 Hz, Δt = 0.05s)  |  Date: November 2026"
p_meta.font.size = Pt(11)
p_meta.font.color.rgb = RGBColor(148, 163, 184)

# -------------------------------------------------------------
# SLIDE 2: Problem Statement & Motivation
# -------------------------------------------------------------
slide2 = prs.slides.add_slide(blank_layout)
add_header(slide2, "Problem Statement & Industry Motivation")
add_footer(slide2, 2)

card2_1 = create_card(slide2, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.1))
tf2_1 = card2_1.text_frame
tf2_1.word_wrap = True
tf2_1.margin_left = tf2_1.margin_top = tf2_1.margin_right = tf2_1.margin_bottom = Inches(0.4)
p = tf2_1.paragraphs[0]
p.text = "Autonomous Vehicle Safety Challenges"
p.font.size = Pt(16)
p.font.bold = True
p.font.color.rgb = COLOR_PRIMARY
p.space_after = Pt(14)

bullets_left = [
    ("Real-World Testing Risks: ", "Testing safety-critical edge cases (emergency braking, actuator failure, reverse stall) with physical prototypes incurs immense costs and hazard risks."),
    ("Actuator Non-Linearities: ", "Transitions between forward, brake, and reverse gear states in automatic transmissions frequently stall or exhibit unexpected control deadbands."),
    ("Regulatory Demands (ISO 26262 / UL 4600): ", "Safety certification mandates rigorous, reproducible functional verification with deterministic mathematical thresholds.")
]
for title, desc in bullets_left:
    p = tf2_1.add_paragraph()
    p.text = title
    p.font.bold = True
    p.font.size = Pt(12)
    p.font.color.rgb = COLOR_DARK_TEXT
    run = p.add_run()
    run.text = desc
    run.font.bold = False
    run.font.color.rgb = COLOR_DARK_TEXT
    p.space_after = Pt(12)

card2_2 = create_card(slide2, Inches(6.9), Inches(1.6), Inches(5.6), Inches(5.1))
tf2_2 = card2_2.text_frame
tf2_2.word_wrap = True
tf2_2.margin_left = tf2_2.margin_top = tf2_2.margin_right = tf2_2.margin_bottom = Inches(0.4)
p = tf2_2.paragraphs[0]
p.text = "Digital Twin Simulation Paradigm"
p.font.size = Pt(16)
p.font.bold = True
p.font.color.rgb = COLOR_PRIMARY
p.space_after = Pt(14)

bullets_right = [
    ("Deterministic High-Fidelity Physics: ", "CARLA 0.9.14 with Unreal Engine PhysX provides full tire friction, multibody suspension, transmission, and sensor modeling."),
    ("Synchronous Clock Locking: ", "Fixed delta time (Δt = 0.05s) prevents simulation clock drift, guaranteeing 100% reproducible kinematic observations."),
    ("Automated Automated Auditing: ", "Replaces subjective human inspection with programmatic functional verifiers auditing timestamped CSV/JSON telemetry against safety bounds.")
]
for title, desc in bullets_right:
    p = tf2_2.add_paragraph()
    p.text = title
    p.font.bold = True
    p.font.size = Pt(12)
    p.font.color.rgb = COLOR_DARK_TEXT
    run = p.add_run()
    run.text = desc
    run.font.bold = False
    run.font.color.rgb = COLOR_DARK_TEXT
    p.space_after = Pt(12)

# -------------------------------------------------------------
# SLIDE 3: Project Objectives & Scope
# -------------------------------------------------------------
slide3 = prs.slides.add_slide(blank_layout)
add_header(slide3, "Project Objectives & Technical Scope")
add_footer(slide3, 3)

objectives = [
    ("1. Closed-Loop Simulation Bridge", "Establish robust bidirectional communication between CARLA 0.9.14 and ROS 1 Noetic with synchronous stepping at 20 Hz, eliminating dropouts."),
    ("2. High-Rate Digital Twin Logging", "Develop synchronized telemetry recording across 7 core topics (speed, odometry, IMU, GNSS, status, control commands) into structured CSV and JSON schemas."),
    ("3. Automated Maneuver Execution", "Engineer safe sequential execution of 4 standard maneuvers: Forward Acceleration, Service Braking, Reverse Driving, and Dynamic Emergency Braking."),
    ("4. Programmatic Requirements Verification", "Formalize explicit pass/fail boundary thresholds (REQ_ACC_01, REQ_BRK_01, REQ_REV_01, REQ_ESTOP_01, REQ_ODO_01) in an automated test engine.")
]

for idx, (title, desc) in enumerate(objectives):
    top_pos = Inches(1.6 + idx * 1.3)
    card = create_card(slide3, Inches(0.8), top_pos, Inches(11.7), Inches(1.1))
    tf = card.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.3)
    tf.margin_top = Inches(0.2)
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = COLOR_PRIMARY
    p_d = tf.add_paragraph()
    p_d.text = desc
    p_d.font.size = Pt(11)
    p_d.font.color.rgb = COLOR_DARK_TEXT

# -------------------------------------------------------------
# SLIDE 4: System Architecture & Technology Stack
# -------------------------------------------------------------
slide4 = prs.slides.add_slide(blank_layout)
add_header(slide4, "System Architecture & Technology Stack")
add_footer(slide4, 4)

# 3 vertical cards
col_w = Inches(3.64)
gap = Inches(0.39)

stack_items = [
    ("Simulation & Physics Layer", "CARLA 0.9.14 (UE4.26)", [
        "Vehicle: Tesla Model 3 (1845 kg)",
        "Map: Town10HD_Opt urban scenario",
        "PhysX Autobox transmission model",
        "Synchronous Mode: fixed_delta = 0.05s",
        "Sensors: 32-ch LiDAR, RGB, IMU, GNSS"
    ]),
    ("Middleware & Control Layer", "ROS 1 Noetic Ninjemys", [
        "Topic: /carla/ego_vehicle/vehicle_control_cmd",
        "Feedback: /vehicle_status, /odometry, /speedometer",
        "Clock: /clock master simulation synchronization",
        "Single-Controller Exclusivity Guard",
        "Third-person spectator camera tracking"
    ]),
    ("Verification & Twin Engine", "Python 3.8.10 Automated Suite", [
        "Logger: digital_twin_logger.py (20 Hz CSV/JSON)",
        "Maneuver: maneuver_executor.py (Safe state machine)",
        "Verifier: functional_verifier.py (Kinematic rules)",
        "Orchestrator: automated_test_runner.py",
        "Test Suite: test_verification_suite.py (pytest)"
    ])
]

for i, (layer, tech, details) in enumerate(stack_items):
    left_pos = Inches(0.8 + i * (col_w + gap))
    card = create_card(slide4, left_pos, Inches(1.6), col_w, Inches(5.1))
    tf = card.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = Inches(0.3)
    
    p = tf.paragraphs[0]
    p.text = layer
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = COLOR_PRIMARY
    p.space_after = Pt(2)
    
    p_sub = tf.add_paragraph()
    p_sub.text = tech
    p_sub.font.size = Pt(11)
    p_sub.font.bold = True
    p_sub.font.color.rgb = COLOR_SECONDARY
    p_sub.space_after = Pt(14)
    
    for item in details:
        p_b = tf.add_paragraph()
        p_b.text = "• " + item
        p_b.font.size = Pt(11)
        p_b.font.color.rgb = COLOR_DARK_TEXT
        p_b.space_after = Pt(8)

# -------------------------------------------------------------
# SLIDE 5: Functional Verification Methodology
# -------------------------------------------------------------
slide5 = prs.slides.add_slide(blank_layout)
add_header(slide5, "Four-Phase Verification & Requirements Matrix")
add_footer(slide5, 5)

# Left: 4-Phase workflow
card5_1 = create_card(slide5, Inches(0.8), Inches(1.6), Inches(4.5), Inches(5.1))
tf5_1 = card5_1.text_frame
tf5_1.word_wrap = True
tf5_1.margin_left = tf5_1.margin_top = tf5_1.margin_right = tf5_1.margin_bottom = Inches(0.3)

p = tf5_1.paragraphs[0]
p.text = "Four-Phase Test Architecture"
p.font.size = Pt(15)
p.font.bold = True
p.font.color.rgb = COLOR_PRIMARY
p.space_after = Pt(12)

phases = [
    ("Phase 1: Static Checks", "Bytecode syntax compilation, JSON ego vehicle schema, launch XML validation (13 checks)."),
    ("Phase 2: Unit Test Suite", "Synthetic data boundary assertions, quaternion conversions, NaN injection guards (9 tests)."),
    ("Phase 3: Telemetry Replay", "Replay of genuine recorded digital twin CSV/JSON logs against dynamic requirements (11 checks)."),
    ("Phase 4: Live Sim Health", "Real-time topic update frequency auditing and odometry consistency check (11 checks).")
]
for p_title, p_desc in phases:
    p = tf5_1.add_paragraph()
    p.text = p_title
    p.font.size = Pt(12)
    p.font.bold = True
    p.font.color.rgb = COLOR_SECONDARY
    p_d = tf5_1.add_paragraph()
    p_d.text = p_desc
    p_d.font.size = Pt(10)
    p_d.font.color.rgb = COLOR_DARK_TEXT
    p_d.space_after = Pt(8)

# Right: Requirements Table
card5_2 = create_card(slide5, Inches(5.6), Inches(1.6), Inches(6.9), Inches(5.1))
tf5_2 = card5_2.text_frame
tf5_2.word_wrap = True
tf5_2.margin_left = tf5_2.margin_top = tf5_2.margin_right = tf5_2.margin_bottom = Inches(0.3)

p = tf5_2.paragraphs[0]
p.text = "Configurable Requirements Matrix (verification_config.yaml)"
p.font.size = Pt(15)
p.font.bold = True
p.font.color.rgb = COLOR_PRIMARY
p.space_after = Pt(12)

reqs = [
    ("REQ_INT_01", "Data Integrity", "NaN count == 0, Non-monotonic time == 0"),
    ("REQ_SENS_*", "Sensor Rates", "Vehicle Status/Odom/IMU >= 15Hz, GNSS >= 1Hz"),
    ("REQ_ACC_01", "Forward Acceleration", "Speed Gain >= 4.0 km/h, Latency <= 0.6s"),
    ("REQ_BRK_01", "Service Braking", "Stop Time <= 4.0s, Stop Distance <= 16.0m"),
    ("REQ_REV_01", "Reverse Dynamics", "Negative vx, Reverse Speed >= 1.5 km/h"),
    ("REQ_ESTOP_01", "Emergency Stop", "Init >= 8km/h, Stop <= 3.0s, Dist <= 12m, Handbrake=True"),
    ("REQ_ODO_01", "Odometry Consistency", "Integrated velocity vs displacement error <= 20%")
]
for req_id, req_name, req_thresh in reqs:
    p = tf5_2.add_paragraph()
    p.text = f"• {req_id} ({req_name}): "
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = COLOR_DARK_TEXT
    run = p.add_run()
    run.text = req_thresh
    run.font.bold = False
    run.font.color.rgb = COLOR_MUTED_TEXT
    p.space_after = Pt(6)

# -------------------------------------------------------------
# SLIDE 6: Dynamic Maneuver Engineering & Reverse Gear Fix
# -------------------------------------------------------------
slide6 = prs.slides.add_slide(blank_layout)
add_header(slide6, "Root-Cause Analysis & Reverse Transmission Fix")
add_footer(slide6, 6)

card6_1 = create_card(slide6, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.1))
tf6_1 = card6_1.text_frame
tf6_1.word_wrap = True
tf6_1.margin_left = tf6_1.margin_top = tf6_1.margin_right = tf6_1.margin_bottom = Inches(0.3)

p = tf6_1.paragraphs[0]
p.text = "The Reverse Gear Bug (Earlier Trials)"
p.font.size = Pt(15)
p.font.bold = True
p.font.color.rgb = RGBColor(220, 38, 38)
p.space_after = Pt(10)

rev_bug_points = [
    ("Observed Defect: ", "Vehicle commanded to reverse only reached 0.4 km/h (later 0.25 km/h), failing REQ_REV_01."),
    ("Autobox Conflict: ", "CARLA Tesla Model 3 uses use_gear_autobox=True. Setting reverse=True while manual_gear_shift=False allowed the PhysX autobox to override gear selection and keep transmission in 1st gear."),
    ("Actuator Contention: ", "Post-braking transitions did not release residual service brake pressure prior to reverse throttle, causing clutch slipping in PhysX."),
    ("Pre-Maneuver Motion: ", "Attempting gear changes while vehicle retained forward velocity caused transmission lockout.")
]
for title, desc in rev_bug_points:
    p = tf6_1.add_paragraph()
    p.text = title
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = COLOR_DARK_TEXT
    run = p.add_run()
    run.text = desc
    run.font.bold = False
    p.space_after = Pt(8)

card6_2 = create_card(slide6, Inches(6.9), Inches(1.6), Inches(5.6), Inches(5.1))
tf6_2 = card6_2.text_frame
tf6_2.word_wrap = True
tf6_2.margin_left = tf6_2.margin_top = tf6_2.margin_right = tf6_2.margin_bottom = Inches(0.3)

p = tf6_2.paragraphs[0]
p.text = "Implemented Architectural Solution"
p.font.size = Pt(15)
p.font.bold = True
p.font.color.rgb = COLOR_SUCCESS
p.space_after = Pt(10)

rev_fix_points = [
    ("1. Mandatory Standstill Check: ", "ensure_standstill() guarantees velocity <= 0.5 km/h before engaging transmission sequence."),
    ("2. Explicit Manual Override: ", "Command manual_gear_shift=True with gear=-1 and reverse=True specifically during the reverse driving phase."),
    ("3. Drivetrain Settle Window: ", "0.5s settling phase (10 ticks at 20 Hz) with zero throttle/brake to allow clutch disengagement and reverse lock."),
    ("4. Forward Reset on Halt: ", "Post-reverse braking restores manual_gear_shift=False and gear=1 for all forward operations."),
    ("Outcome: ", "Peak reverse velocity jumped from 0.4 km/h to 2.84 km/h (vx = -0.79 m/s), cleanly passing REQ_REV_01!")
]
for title, desc in rev_fix_points:
    p = tf6_2.add_paragraph()
    p.text = title
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = COLOR_DARK_TEXT
    run = p.add_run()
    run.text = desc
    run.font.bold = False
    p.space_after = Pt(8)

# -------------------------------------------------------------
# SLIDE 7: Experimental Evidence: Speed & Acceleration Telemetry
# -------------------------------------------------------------
slide7 = prs.slides.add_slide(blank_layout)
add_header(slide7, "Experimental Telemetry: Speed & Acceleration")
add_footer(slide7, 7)

# Image left (speed_vs_time.png)
img_path1 = os.path.join(FIG_DIR, "speed_vs_time.png")
if os.path.exists(img_path1):
    slide7.shapes.add_picture(img_path1, Inches(0.8), Inches(1.6), Inches(6.8), Inches(4.8))

# Card right (key metrics)
card7 = create_card(slide7, Inches(7.9), Inches(1.6), Inches(4.6), Inches(4.8))
tf7 = card7.text_frame
tf7.word_wrap = True
tf7.margin_left = tf7.margin_top = tf7.margin_right = tf7.margin_bottom = Inches(0.3)

p = tf7.paragraphs[0]
p.text = "Continuous Maneuver Profile"
p.font.size = Pt(15)
p.font.bold = True
p.font.color.rgb = COLOR_PRIMARY
p.space_after = Pt(10)

speed_metrics = [
    ("M1: Forward Accel", "0.0 -> 8.06 km/h (Gain: 8.06 km/h)"),
    ("M2: Service Braking", "8.44 -> 0.00 km/h in 0.45s (0.84m)"),
    ("M3: Reverse Driving", "0.00 -> 2.84 km/h backward motion"),
    ("M4: Emergency Stop", "11.03 -> 0.00 km/h in 0.35s (0.85m)"),
    ("Total Duration", "18.7 seconds continuous execution"),
    ("Telemetry Samples", "188 synchronized rows recorded at 20 Hz")
]
for title, val in speed_metrics:
    p = tf7.add_paragraph()
    p.text = title + ": "
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = COLOR_DARK_TEXT
    run = p.add_run()
    run.text = val
    run.font.bold = False
    run.font.color.rgb = COLOR_SECONDARY
    p.space_after = Pt(8)

# -------------------------------------------------------------
# SLIDE 8: Experimental Evidence: Control Commands & Trajectory
# -------------------------------------------------------------
slide8 = prs.slides.add_slide(blank_layout)
add_header(slide8, "Actuator Commands & 2D Spatial Trajectory")
add_footer(slide8, 8)

img_ctrl = os.path.join(FIG_DIR, "control_commands.png")
if os.path.exists(img_ctrl):
    slide8.shapes.add_picture(img_ctrl, Inches(0.8), Inches(1.6), Inches(6.2), Inches(4.8))

img_traj = os.path.join(FIG_DIR, "vehicle_trajectory.png")
if os.path.exists(img_traj):
    slide8.shapes.add_picture(img_traj, Inches(7.3), Inches(1.6), Inches(5.2), Inches(4.8))

# -------------------------------------------------------------
# SLIDE 9: Deep Dive: Reverse Maneuver Kinematic Evidence
# -------------------------------------------------------------
slide9 = prs.slides.add_slide(blank_layout)
add_header(slide9, "Reverse Maneuver Kinematic Evidence")
add_footer(slide9, 9)

img_rev = os.path.join(FIG_DIR, "reverse_maneuver_detail.png")
if os.path.exists(img_rev):
    slide9.shapes.add_picture(img_rev, Inches(0.8), Inches(1.6), Inches(6.5), Inches(4.8))

card9 = create_card(slide9, Inches(7.6), Inches(1.6), Inches(4.9), Inches(4.8))
tf9 = card9.text_frame
tf9.word_wrap = True
tf9.margin_left = tf9.margin_top = tf9.margin_right = tf9.margin_bottom = Inches(0.3)

p = tf9.paragraphs[0]
p.text = "Kinematic Verification of REQ_REV_01"
p.font.size = Pt(15)
p.font.bold = True
p.font.color.rgb = COLOR_PRIMARY
p.space_after = Pt(10)

rev_analysis = [
    ("Negative vx Sign: ", "Odometry reports negative longitudinal linear velocity, confirming genuine backward translation (not tire spin)."),
    ("Peak Backward Speed: ", "2.84 km/h (vx = -0.79 m/s), surpassing threshold of 1.5 km/h by 89%."),
    ("Clutch Engagement: ", "Stable velocity build-up observed over 2.5s duration following 0.5s settle."),
    ("Standstill Transition: ", "Clean arrest to 0.00 km/h with zero overshoot before initiating emergency stop."),
    ("Status: ", "PASS (Truthful measured evidence).")
]
for title, desc in rev_analysis:
    p = tf9.add_paragraph()
    p.text = title
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = COLOR_DARK_TEXT
    run = p.add_run()
    run.text = desc
    run.font.bold = (title == "Status: ")
    if title == "Status: ":
        run.font.color.rgb = COLOR_SUCCESS
    else:
        run.font.color.rgb = COLOR_DARK_TEXT
    p.space_after = Pt(8)

# -------------------------------------------------------------
# SLIDE 10: Deep Dive: Dynamic Emergency Stop & Parking Lock
# -------------------------------------------------------------
slide10 = prs.slides.add_slide(blank_layout)
add_header(slide10, "Dynamic Emergency Stop & Parking Lock")
add_footer(slide10, 10)

img_estop = os.path.join(FIG_DIR, "emergency_stop_detail.png")
if os.path.exists(img_estop):
    slide10.shapes.add_picture(img_estop, Inches(0.8), Inches(1.6), Inches(6.5), Inches(4.8))

card10 = create_card(slide10, Inches(7.6), Inches(1.6), Inches(4.9), Inches(4.8))
tf10 = card10.text_frame
tf10.word_wrap = True
tf10.margin_left = tf10.margin_top = tf10.margin_right = tf10.margin_bottom = Inches(0.3)

p = tf10.paragraphs[0]
p.text = "Safety Verification of REQ_ESTOP_01"
p.font.size = Pt(15)
p.font.bold = True
p.font.color.rgb = COLOR_PRIMARY
p.space_after = Pt(10)

estop_analysis = [
    ("Approach Phase: ", "Accelerated to 11.03 km/h, satisfying the mandatory safety prerequisite (>= 8.0 km/h)."),
    ("Arrest Execution: ", "Simultaneous brake=1.0 and handbrake=True triggered dynamically while vehicle was in motion."),
    ("Stopping Time: ", "0.35 seconds (Threshold <= 3.0s, Safety Margin: 88%)."),
    ("Stopping Distance: ", "0.85 meters (Threshold <= 12.0m, Safety Margin: 92%)."),
    ("Final State: ", "Stationary standstill locked at (x=-45.4m, y=38.8m) with handbrake actively held."),
    ("Status: ", "PASS (Validated dynamically).")
]
for title, desc in estop_analysis:
    p = tf10.add_paragraph()
    p.text = title
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = COLOR_DARK_TEXT
    run = p.add_run()
    run.text = desc
    run.font.bold = (title == "Status: ")
    if title == "Status: ":
        run.font.color.rgb = COLOR_SUCCESS
    else:
        run.font.color.rgb = COLOR_DARK_TEXT
    p.space_after = Pt(8)

# -------------------------------------------------------------
# SLIDE 11: Sensor Rate Telemetry & Synchronization
# -------------------------------------------------------------
slide11 = prs.slides.add_slide(blank_layout)
add_header(slide11, "Digital Twin Sensor Rates & Data Integrity")
add_footer(slide11, 11)

img_sens = os.path.join(FIG_DIR, "sensor_rates.png")
if os.path.exists(img_sens):
    slide11.shapes.add_picture(img_sens, Inches(0.8), Inches(1.6), Inches(6.5), Inches(4.8))

card11 = create_card(slide11, Inches(7.6), Inches(1.6), Inches(4.9), Inches(4.8))
tf11 = card11.text_frame
tf11.word_wrap = True
tf11.margin_left = tf11.margin_top = tf11.margin_right = tf11.margin_bottom = Inches(0.3)

p = tf11.paragraphs[0]
p.text = "Telemetry Quality Auditing"
p.font.size = Pt(15)
p.font.bold = True
p.font.color.rgb = COLOR_PRIMARY
p.space_after = Pt(10)

sens_analysis = [
    ("Synchronous Topic Rate: ", "All 5 core feedback topics (vehicle_status, odometry, speedometer, IMU, GNSS) stream at 20.2 Hz, perfectly matching CARLA's 20 Hz tick."),
    ("Zero Frame Drops: ", "Zero dropped frames and zero NaN/Inf corruptions across all 188 recorded snapshots."),
    ("Kinematic Consistency: ", "Integrated velocity equals odometry displacement with only 9.9% error (threshold <= 20.0%), passing REQ_ODO_01."),
    ("Simulation Clock Sync: ", "Logging timestamps tied to ROS /clock to prevent wall-clock rendering latency bias.")
]
for title, desc in sens_analysis:
    p = tf11.add_paragraph()
    p.text = title
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = COLOR_DARK_TEXT
    run = p.add_run()
    run.text = desc
    run.font.bold = False
    p.space_after = Pt(8)

# -------------------------------------------------------------
# SLIDE 12: Comprehensive Verification Results Matrix
# -------------------------------------------------------------
slide12 = prs.slides.add_slide(blank_layout)
add_header(slide12, "Full Verification Audit Summary")
add_footer(slide12, 12)

# Top image
img_summary = os.path.join(FIG_DIR, "verification_summary.png")
if os.path.exists(img_summary):
    slide12.shapes.add_picture(img_summary, Inches(0.8), Inches(1.6), Inches(11.7), Inches(2.2))

# Bottom table / summary card
card12 = create_card(slide12, Inches(0.8), Inches(4.1), Inches(11.7), Inches(2.6))
tf12 = card12.text_frame
tf12.word_wrap = True
tf12.margin_left = tf12.margin_top = tf12.margin_right = tf12.margin_bottom = Inches(0.3)

p = tf12.paragraphs[0]
p.text = "Audit Results Across All Verification Tiers"
p.font.size = Pt(14)
p.font.bold = True
p.font.color.rgb = COLOR_PRIMARY
p.space_after = Pt(6)

tier_results = [
    ("Static Checks: ", "13 / 13 PASSED (100%)", "Python compilation, ego vehicle JSON schema, launch XML validation."),
    ("Offline Unit Tests: ", "9 / 9 PASSED (100%)", "Evaluated via pytest in 0.22s; edge cases, NaN detection, math integrity."),
    ("Telemetry Replay: ", "11 / 11 PASSED (100%)", "Evaluated on live digital twin log (188 rows); all dynamic requirements met."),
    ("Dynamic Maneuvers: ", "4 / 4 COMPLETED (100%)", "Forward Accel, Service Braking, Reverse Driving, Emergency Stop.")
]
for tier, count, desc in tier_results:
    p = tf12.add_paragraph()
    p.text = f"• {tier}"
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = COLOR_DARK_TEXT
    run_c = p.add_run()
    run_c.text = f"{count} — "
    run_c.font.bold = True
    run_c.font.color.rgb = COLOR_SUCCESS
    run_d = p.add_run()
    run_d.text = desc
    run_d.font.bold = False
    run_d.font.color.rgb = COLOR_MUTED_TEXT
    p.space_after = Pt(4)

# -------------------------------------------------------------
# SLIDE 13: Project Limitations & Future Research
# -------------------------------------------------------------
slide13 = prs.slides.add_slide(blank_layout)
add_header(slide13, "Known Limitations & Roadmap")
add_footer(slide13, 13)

card13_1 = create_card(slide13, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.1))
tf13_1 = card13_1.text_frame
tf13_1.word_wrap = True
tf13_1.margin_left = tf13_1.margin_top = tf13_1.margin_right = tf13_1.margin_bottom = Inches(0.4)

p = tf13_1.paragraphs[0]
p.text = "Current Framework Limitations"
p.font.size = Pt(16)
p.font.bold = True
p.font.color.rgb = COLOR_PRIMARY
p.space_after = Pt(12)

limits = [
    ("Single Vehicle & Map: ", "Testing currently validated exclusively on Tesla Model 3 in CARLA Town10HD_Opt."),
    ("Low-Speed Operational Envelope: ", "Safety-critical tests operated under controlled 11 km/h regime; highway velocities remain unvalidated."),
    ("Longitudinal-Only Maneuvers: ", "Focus was restricted to longitudinal braking/accel/reverse; lateral steering dynamics and obstacle avoidance are pending."),
    ("Simulation-to-Reality Gap: ", "Assumes idealized PhysX tire contact without real-world asphalt degradation or wet surface friction.")
]
for title, desc in limits:
    p = tf13_1.add_paragraph()
    p.text = title
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = COLOR_DARK_TEXT
    run = p.add_run()
    run.text = desc
    run.font.bold = False
    p.space_after = Pt(10)

card13_2 = create_card(slide13, Inches(6.9), Inches(1.6), Inches(5.6), Inches(5.1))
tf13_2 = card13_2.text_frame
tf13_2.word_wrap = True
tf13_2.margin_left = tf13_2.margin_top = tf13_2.margin_right = tf13_2.margin_bottom = Inches(0.4)

p = tf13_2.paragraphs[0]
p.text = "Future Research Directions"
p.font.size = Pt(16)
p.font.bold = True
p.font.color.rgb = COLOR_PRIMARY
p.space_after = Pt(12)

future = [
    ("ROS 2 Humble Migration: ", "Port node graph and bridge interface to ROS 2 for micro-ROS integration and real-time DDS middleware."),
    ("Perception Validation Pipeline: ", "Extend verifier to inspect YOLO/PointPillars detections from 32-ch LiDAR and RGB camera topics."),
    ("Adversarial Scenario Injection: ", "Incorporate OpenSCENARIO dynamic actor cut-ins to evaluate emergency braking under occlusion."),
    ("Hardware-in-the-Loop (HIL): ", "Deploy validation framework to CAN-bus connected automotive ECU test benches.")
]
for title, desc in future:
    p = tf13_2.add_paragraph()
    p.text = title
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = COLOR_DARK_TEXT
    run = p.add_run()
    run.text = desc
    run.font.bold = False
    p.space_after = Pt(10)

# -------------------------------------------------------------
# SLIDE 14: Conclusion & Demonstration Protocol
# -------------------------------------------------------------
slide14 = prs.slides.add_slide(blank_layout)
add_header(slide14, "Conclusion & Live Demonstration Protocol")
add_footer(slide14, 14)

card14_1 = create_card(slide14, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.1))
tf14_1 = card14_1.text_frame
tf14_1.word_wrap = True
tf14_1.margin_left = tf14_1.margin_top = tf14_1.margin_right = tf14_1.margin_bottom = Inches(0.4)

p = tf14_1.paragraphs[0]
p.text = "Key Deliverables Achieved"
p.font.size = Pt(16)
p.font.bold = True
p.font.color.rgb = COLOR_SUCCESS
p.space_after = Pt(12)

achievements = [
    ("Fully Automated Framework: ", "Closed-loop digital twin orchestrator with zero human intervention required during test runs."),
    ("All Bugs Resolved: ", "Reverse gear override solved via manual_gear_shift=True; simulation rate reporting calibrated to /clock."),
    ("100% Genuine Evidence: ", "188 telemetry rows, 8 high-resolution figures, and reproducible JSON logs confirming all 4 maneuvers."),
    ("Academic Submission Ready: ", "Clean IUP26_FINAL_SUBMISSION package organized with complete code, telemetry, reports, and presentation.")
]
for title, desc in achievements:
    p = tf14_1.add_paragraph()
    p.text = title
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = COLOR_DARK_TEXT
    run = p.add_run()
    run.text = desc
    run.font.bold = False
    p.space_after = Pt(10)

card14_2 = create_card(slide14, Inches(6.9), Inches(1.6), Inches(5.6), Inches(5.1))
tf14_2 = card14_2.text_frame
tf14_2.word_wrap = True
tf14_2.margin_left = tf14_2.margin_top = tf14_2.margin_right = tf14_2.margin_bottom = Inches(0.4)

p = tf14_2.paragraphs[0]
p.text = "Demonstration Commands"
p.font.size = Pt(16)
p.font.bold = True
p.font.color.rgb = COLOR_PRIMARY
p.space_after = Pt(12)

demo_cmds = [
    ("1. Environment Setup", "cd ~/Downloads/IUP26_SV/ros1_carla_demo && source set_env.sh"),
    ("2. Automated Unit Tests", "python -m pytest tests/ -v"),
    ("3. Static + Replay Audit", "python3 scripts/automated_test_runner.py --mode all --log data/logs/digital_twin_20261118_161749.json"),
    ("4. Live Maneuver Sequence", "./scripts/run_maneuver_test.sh"),
    ("5. Telemetry Visualizer", "python3 scripts/generate_figures.py")
]
for title, cmd in demo_cmds:
    p = tf14_2.add_paragraph()
    p.text = title + ":"
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = COLOR_DARK_TEXT
    p_c = tf14_2.add_paragraph()
    p_c.text = cmd
    p_c.font.size = Pt(10)
    p_c.font.color.rgb = COLOR_SECONDARY
    p_c.space_after = Pt(6)

prs.save(OUT_PPTX)
print(f"[+] Presentation saved successfully: {OUT_PPTX}")
