import cv2
import mediapipe as mp
import serial
import time

# Adjust port name to your setup
arduino = serial.Serial('COM4', 9600)
time.sleep(2)

mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7, min_tracking_confidence=0.5)

tip_ids = [4, 8, 12, 16, 20]  # Thumb, Index, Middle, Ring, Pinky tip IDs
cap = cv2.VideoCapture(0)

last_detect_time = time.time()
hand_present = False

while True:
    success, img = cap.read()
    if not success:
        break
        
    img = cv2.flip(img, 1)  # Flip horizontally for mirror effect
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = hands.process(img_rgb)

    finger_status = [0, 0, 0, 0, 0]  # All fingers DOWN initially

    if results.multi_hand_landmarks:
        hand_present = True
        last_detect_time = time.time()

        for handLms in results.multi_hand_landmarks:
            lm_list = []
            h, w, _ = img.shape
            for id, lm in enumerate(handLms.landmark):
                lm_list.append((int(lm.x * w), int(lm.y * h)))

            # Get hand orientation
            if results.multi_handedness:
                hand_label = results.multi_handedness[0].classification[0].label
            else:
                hand_label = "Right"

            # THUMB detection (based on x-coordinate)
            thumb_tip = lm_list[tip_ids[0]]
            thumb_ip = lm_list[tip_ids[0] - 1]  # Thumb IP joint
            
            if hand_label == "Right":
                # For right hand, thumb is up if tip is to the right of IP joint
                if thumb_tip[0] > thumb_ip[0]:
                    finger_status[0] = 1
            else:
                # For left hand, thumb is up if tip is to the left of IP joint
                if thumb_tip[0] < thumb_ip[0]:
                    finger_status[0] = 1

            # OTHER FINGERS detection (based on y-coordinate)
            # A finger is UP if its tip is HIGHER (smaller y) than the middle joint
            for i in range(1, 5):
                finger_tip = lm_list[tip_ids[i]]
                finger_pip = lm_list[tip_ids[i] - 2]  # PIP joint
                
                if finger_tip[1] < finger_pip[1]:  # Tip is above PIP joint
                    finger_status[i] = 1

            # Draw colored circles on fingertips based on status
            for i, tip_id in enumerate(tip_ids):
                if finger_status[i] == 1:
                    cv2.circle(img, lm_list[tip_id], 12, (0, 255, 0), -1)  # Green = UP
                else:
                    cv2.circle(img, lm_list[tip_id], 8, (0, 0, 255), -1)   # Red = DOWN

            # Print for debugging
            print(f"Finger status: {finger_status} -> LEDs to turn ON: {sum(finger_status)}")

            # Send to Arduino
            data_str = ",".join(str(x) for x in finger_status)
            arduino.write((data_str + "\n").encode())

            # Draw hand landmarks
            mp_draw.draw_landmarks(img, handLms, mp_hands.HAND_CONNECTIONS)

    else:
        # No hand detected
        if hand_present and time.time() - last_detect_time > 1:
            arduino.write(b"0,0,0,0,0\n")
            print("No hand detected - All LEDs OFF")
            hand_present = False

    # Display info on screen
    cv2.putText(img, f"Fingers UP: {sum(finger_status)}", (10, 30),
               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    
    # Display individual finger status
    finger_names = ["Thumb", "Index", "Middle", "Ring", "Pinky"]
    y_offset = 70
    for i, name in enumerate(finger_names):
        color = (0, 255, 0) if finger_status[i] == 1 else (0, 0, 255)
        cv2.putText(img, f"{name}: {finger_status[i]}", (10, y_offset + i*30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

    cv2.imshow("Finger Control LEDs", img)
    
    if cv2.waitKey(1) & 0xFF == 27:  # ESC key
        break

cap.release()
arduino.close()
cv2.destroyAllWindows()