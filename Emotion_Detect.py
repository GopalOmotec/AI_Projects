import cv2
import numpy as np
import mediapipe as mp
from deepface import DeepFace
import tensorflow as tf
from PIL import Image, ImageDraw, ImageFont
import os

# Initialize Mediapipe Face Detection
mp_face_detection = mp.solutions.face_detection
face_detection = mp_face_detection.FaceDetection(min_detection_confidence=0.6)

# Emoji mapping (actual Unicode emojis)
emoji_paths = {
    "happy": "😊",
    "sad": "😢",
    "angry": "😠",
    "surprise": "😲",
    "neutral": "😐",
    "fear": "😨",
    "disgust": "🤢"
}

# Try to load a font that supports emojis
try:
    # For Windows
    font_path = "C:/Windows/Fonts/seguiemj.ttf"  # Segoe UI Emoji
    if not os.path.exists(font_path):
        # Alternative Windows font
        font_path = "C:/Windows/Fonts/arial.ttf"
    font = ImageFont.truetype(font_path, 32)
except:
    # Fallback to default font
    font = ImageFont.load_default()

def draw_text_with_emoji(img, text, position, color=(0, 255, 0), font_size=32):
    """Draw text with emoji support using PIL"""
    # Convert OpenCV BGR to RGB for PIL
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    pil_img = Image.fromarray(img_rgb)
    
    # Create draw object
    draw = ImageDraw.Draw(pil_img)
    
    # Use truetype font if available
    try:
        font = ImageFont.truetype(font_path, font_size)
    except:
        font = ImageFont.load_default()
    
    # Draw text
    draw.text(position, text, font=font, fill=color[::-1])  # RGB for PIL
    
    # Convert back to OpenCV BGR
    return cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

# Start the webcam
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)  # Increase frame width
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)   # Increase frame height

print("Starting Emotion Detection with Emoji support...")
print("Press 'q' to quit")

while True:
    ret, frame = cap.read()
    if not ret:
        break

    # Convert frame to RGB for Mediapipe
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    # Detect faces using Mediapipe
    results = face_detection.process(rgb_frame)

    # If a face is detected
    if results.detections:
        for detection in results.detections:
            bboxC = detection.location_data.relative_bounding_box
            h, w, _ = frame.shape
            x, y, w, h = int(bboxC.xmin * w), int(bboxC.ymin * h), int(bboxC.width * w), int(bboxC.height * h)
            
            # Ensure coordinates are within frame
            x = max(0, x)
            y = max(0, y)
            w = min(w, frame.shape[1] - x)
            h = min(h, frame.shape[0] - y)

            # Extract face region
            if h > 0 and w > 0:
                face_roi = frame[y:y+h, x:x+w]

                try:
                    # Perform emotion recognition using DeepFace
                    analysis = DeepFace.analyze(face_roi, actions=['emotion'], 
                                               enforce_detection=False, silent=True)
                    dominant_emotion = analysis[0]['dominant_emotion']
                    
                    # Get confidence scores
                    confidence = analysis[0]['emotion'][dominant_emotion]

                    # Get emoji for the emotion
                    emoji = emoji_paths.get(dominant_emotion, "😐")
                    
                    # Create text with emoji
                    text = f"{dominant_emotion} {emoji} {confidence:.1f}%"
                    
                    # Draw text with emoji using PIL
                    frame = draw_text_with_emoji(frame, text, (x, y-40), 
                                                color=(0, 255, 0), font_size=28)

                    # Draw a rectangle around the detected face
                    cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                    
                    # Draw confidence bar
                    bar_length = int(w * confidence / 100)
                    cv2.rectangle(frame, (x, y + h + 5), (x + bar_length, y + h + 10), 
                                (0, 255, 0), -1)

                except Exception as e:
                    print("Emotion Detection Error:", e)

    # Add instructions
    cv2.putText(frame, "Press 'q' to quit", (10, 30), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

    # Display the frame
    cv2.imshow("Emotion Detection with Emoji", frame)

    # Press 'q' to exit
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Release resources
cap.release()
cv2.destroyAllWindows()