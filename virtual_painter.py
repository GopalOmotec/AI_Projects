import os
import sys
import subprocess
import importlib

# ---------- AUTO INSTALL REQUIRED PACKAGES ----------
def install_package(package_name):
    """Install a package using pip"""
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", package_name])
        return True
    except subprocess.CalledProcessError as e:
        print(f"Failed to install {package_name}: {e}")
        return False

# Check and install required packages
required_packages = {
    'cv2': 'opencv-python',
    'numpy': 'numpy',
    'mediapipe': 'mediapipe==0.10.9'
}

print("Checking required packages...")
for module_name, package_name in required_packages.items():
    try:
        globals()[module_name] = importlib.import_module(module_name)
        print(f"✓ {package_name} already installed")
    except ImportError:
        print(f"Installing {package_name}...")
        if install_package(package_name):
            try:
                globals()[module_name] = importlib.import_module(module_name)
                print(f"✓ {package_name} installed successfully")
            except ImportError:
                print(f"✗ Failed to import {package_name} after installation")
                print(f"Please install manually: pip install {package_name}")
                input("Press Enter to exit...")
                sys.exit(1)
        else:
            print(f"✗ Failed to install {package_name}")
            input("Press Enter to exit...")
            sys.exit(1)

print("\n" + "="*50)
print("All packages loaded successfully!")
print("="*50 + "\n")

# ---------- IMPORT LIBRARIES ----------
# Note: These are now available through the globals() dict above
# But we'll also import them directly for clarity
import cv2
import numpy as np
import mediapipe as mp

# ---------- Initialize MediaPipe ----------
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils
hands = mp_hands.Hands(min_detection_confidence=0.8, min_tracking_confidence=0.8)

# ---------- Start Webcam ----------
print("Initializing camera...")
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Error: Could not open camera")
    print("Please check:")
    print("1. Your camera is connected")
    print("2. No other application is using the camera")
    print("3. You have given camera permissions")
    input("Press Enter to exit...")
    sys.exit(1)

# Get frame to initialize canvas
ret, frame = cap.read()
if not ret:
    print("Error: Could not read from camera")
    cap.release()
    input("Press Enter to exit...")
    sys.exit(1)

# Initialize variables
prev_x, prev_y = 0, 0
color_index = 0  # Default red
colors = [
    (0, 0, 255),      # Red
    (0, 255, 0),      # Green
    (255, 0, 0),      # Blue
    (0, 255, 255),    # Yellow
    (255, 0, 255),    # Pink
    (255, 255, 0),    # Cyan
    (0, 0, 0)         # Eraser (Black)
]
color_names = ["Red", "Green", "Blue", "Yellow", "Pink", "Cyan", "Eraser"]
thickness = 5
eraser_thickness = 50

# Create canvas
canvas = np.zeros_like(frame)

print("\n" + "="*50)
print("🎨 AIR CANVAS STARTED!")
print("="*50)
print("📝 INSTRUCTIONS:")
print("  • Use your INDEX FINGER to draw")
print("  • Select COLORS from the top bar")
print("  • Adjust THICKNESS at left edge (up = thicker)")
print("  • Press 'q' to quit")
print("="*50 + "\n")

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        print("Error: Failed to capture frame")
        break

    # Flip frame horizontally for mirror effect
    frame = cv2.flip(frame, 1)
    h, w, _ = frame.shape

    # Resize canvas if frame size changed
    if canvas.shape != frame.shape:
        canvas = np.zeros_like(frame)

    bar_height = 50

    # Draw color selection bar
    for i, c in enumerate(colors):
        # Highlight selected color
        if i == color_index and c != (0, 0, 0):
            cv2.rectangle(frame, (i * 100 - 2, -2), ((i + 1) * 100 + 2, bar_height + 2), (255, 255, 255), 2)
        
        cv2.rectangle(frame, (i * 100, 0), ((i + 1) * 100, bar_height), c, -1)
        
        # Text color based on background
        text_color = (255, 255, 255) if c != (255, 255, 0) else (0, 0, 0)
        cv2.putText(
            frame,
            color_names[i][0],  # First letter only
            (i * 100 + 45, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            text_color,
            2
        )

    # Process hand landmarks
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = hands.process(rgb)

    if result.multi_hand_landmarks:
        for hand_landmarks in result.multi_hand_landmarks:
            # Draw hand landmarks on frame (optional - comment out if you don't want to see them)
            # mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

            # Get index finger tip position
            index_tip = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
            x = int(index_tip.x * w)
            y = int(index_tip.y * h)

            # Draw a small circle at finger tip
            cv2.circle(frame, (x, y), 10, (0, 255, 0), -1)

            # Color selection (top bar)
            if y < bar_height:
                new_color_index = min(x // 100, len(colors) - 1)
                if new_color_index != color_index:
                    color_index = new_color_index
                    print(f"Selected: {color_names[color_index]}")
                prev_x, prev_y = 0, 0  # Reset to avoid connecting lines
                continue

            # Thickness control (left edge)
            if x < 50:
                thickness = max(2, min(20, y // 20))

            # Drawing
            if prev_x != 0 and prev_y != 0:  # Only draw if we have a previous point
                current_color = colors[color_index]
                if current_color == (0, 0, 0):  # Eraser
                    cv2.circle(canvas, (x, y), eraser_thickness, (0, 0, 0), -1)
                else:  # Drawing with selected color
                    cv2.line(canvas, (prev_x, prev_y), (x, y), current_color, thickness)

            prev_x, prev_y = x, y
    else:
        # Reset previous coordinates when hand is not detected
        prev_x, prev_y = 0, 0

    # Combine camera feed with canvas
    combined = cv2.addWeighted(frame, 0.5, canvas, 0.5, 0)

    # Add UI information
    # Thickness indicator
    if thickness > 0:
        cv2.putText(combined, f"Thickness: {thickness}", (10, h - 50),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

    # Current color indicator
    current_color = colors[color_index]
    color_display = color_names[color_index]
    if current_color == (0, 0, 0):
        color_display = "ERASER"
    cv2.putText(combined, f"Color: {color_display}", (10, h - 20),
               cv2.FONT_HERSHEY_SIMPLEX, 0.7, current_color if current_color != (0, 0, 0) else (255, 255, 255), 2)

    # Clear canvas instruction
    cv2.putText(combined, "Press 'c' to clear", (w - 200, 30),
               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

    cv2.imshow("Air Canvas", combined)

    # Handle keyboard input
    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break
    elif key == ord('c'):
        canvas = np.zeros_like(frame)
        print("Canvas cleared")

# Cleanup
cap.release()
cv2.destroyAllWindows()
print("\n👋 Air Canvas closed. Thank you for using!")