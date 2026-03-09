import cv2
import pygame
import numpy as np
import mediapipe as mp
from pygame.locals import *
from math import sqrt

# Initialize Pygame
pygame.init()
WIDTH, HEIGHT = 1380, 820
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("AI Drum Box - Extended")
clock = pygame.time.Clock()



# Drum kits
kit1 = {
    "snare": "snare.wav",
    "tom": "tom.wav",
    "floor_tom": "floor_tom.wav",
    "hi_hat": "hi_hat.wav",
    "ride_cymbal": "ride_cymbal.wav",
    "bass": "bass.wav"
}

kit2 = {
    "snare": "jazz_snare.wav",
    "tom": "jazz_tom.wav",
    "floor_tom": "jazz_floor.wav",
    "hi_hat": "jazz_hat.wav",
    "ride_cymbal": "jazz_ride.wav",
    "bass": "jazz_bass.wav"
}

drum_kits = [kit1, kit2]
current_kit = 0

def load_kit(index):
    kit = drum_kits[index]
    return {name: pygame.mixer.Sound(path) for name, path in kit.items()}

drum_sounds = load_kit(current_kit)

# Load drum images with fallback if missing
drum_textures = {}
for name in kit1:
    try:
        drum_textures[name] = pygame.image.load(f"{name}.png").convert_alpha()
    except pygame.error:
        print(f"Warning: {name}.png not found.")
        drum_textures[name] = pygame.Surface((100, 100))
        drum_textures[name].fill((100, 100, 100))

# Drum positions on screen
drum_positions = {
    "snare": (300, 500),
    "tom": (680, 400),
    "floor_tom": (950, 500),
    "hi_hat": (150, 300),
    "ride_cymbal": (1100, 300),
    "bass": (640, 600)
}

hit_animations = {name: 0 for name in drum_positions}
drum_cooldowns = {name: 0 for name in drum_positions}
cymbal_cooldown = 0
MAX_ANIMATION_FRAMES = 10
COOLDOWN_FRAMES = 10

# MediaPipe setup
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=2, min_detection_confidence=0.7, min_tracking_confidence=0.5)

# Webcam setup
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)

def calculate_velocity(prev_pos, current_pos):
    return sqrt((current_pos[0] - prev_pos[0]) ** 2 + (current_pos[1] - prev_pos[1]) ** 2)

def is_hitting_drum(hand_pos, drum_name):
    x, y = hand_pos
    cx, cy = drum_positions[drum_name]
    return sqrt((x - cx) ** 2 + (y - cy) ** 2) < 120

def draw_drums():
    for name, pos in drum_positions.items():
        texture = drum_textures[name]
        if hit_animations[name] > 0:
            scale = 1 + hit_animations[name] * 0.01
            tex = pygame.transform.scale(texture, (int(texture.get_width()*scale), int(texture.get_height()*scale)))
            screen.blit(tex, (pos[0] - tex.get_width()//2, pos[1] - tex.get_height()//2))
            hit_animations[name] -= 1
        else:
            screen.blit(texture, (pos[0] - texture.get_width()//2, pos[1] - texture.get_height()//2))

def draw_drumsticks(index_pos, middle_pos):
    if index_pos and middle_pos:
        pygame.draw.line(screen, (161, 102, 47), index_pos, middle_pos, 20)
        pygame.draw.circle(screen, (0, 0, 0), index_pos, 18)

def get_finger_distance(p1, p2):
    return sqrt((p1.x - p2.x)**2 + (p1.y - p2.y)**2)

def main():
    global drum_sounds, drum_textures, drum_positions, hit_animations, cymbal_cooldown, current_kit

    prev_positions = {"Left": None, "Right": None}
    can_switch_kit = True

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.cvtColor(cv2.flip(frame, 1), cv2.COLOR_BGR2RGB)
        results = hands.process(frame)

        screen.fill((18, 18, 18))
        draw_drums()

        hand_labels = []
        if results.multi_handedness:
            hand_labels = [h.classification[0].label for h in results.multi_handedness]

        if results.multi_hand_landmarks:
            for i, hand_landmarks in enumerate(results.multi_hand_landmarks):
                hand_label = hand_labels[i] if i < len(hand_labels) else f"Hand{i}"
                index_tip = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
                middle_tip = hand_landmarks.landmark[mp_hands.HandLandmark.MIDDLE_FINGER_TIP]
                thumb_tip = hand_landmarks.landmark[mp_hands.HandLandmark.THUMB_TIP]

                index_pos = (int(index_tip.x * WIDTH), int(index_tip.y * HEIGHT))
                middle_pos = (int(middle_tip.x * WIDTH), int(middle_tip.y * HEIGHT))

                draw_drumsticks(index_pos, middle_pos)

                prev_pos = prev_positions.get(hand_label)
                prev_positions[hand_label] = index_pos

                if prev_pos:
                    velocity = calculate_velocity(prev_pos, index_pos)
                    if velocity > 60:
                        for drum in drum_positions:
                            if is_hitting_drum(index_pos, drum) and drum_cooldowns[drum] == 0:
                                drum_sounds[drum].play()
                                hit_animations[drum] = MAX_ANIMATION_FRAMES
                                drum_cooldowns[drum] = COOLDOWN_FRAMES

                # Gesture to switch kits
                if get_finger_distance(thumb_tip, index_tip) < 0.04:
                    if can_switch_kit:
                        current_kit = (current_kit + 1) % len(drum_kits)
                        drum_sounds = load_kit(current_kit)
                        can_switch_kit = False
                else:
                    can_switch_kit = True

            # Clap detection
            if len(results.multi_hand_landmarks) == 2:
                i1 = results.multi_hand_landmarks[0].landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
                i2 = results.multi_hand_landmarks[1].landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
                if get_finger_distance(i1, i2) < 0.03 and cymbal_cooldown == 0:
                    drum_sounds["ride_cymbal"].play()
                    hit_animations["ride_cymbal"] = MAX_ANIMATION_FRAMES
                    cymbal_cooldown = 15

        # Cooldown update
        for drum in drum_cooldowns:
            if drum_cooldowns[drum] > 0:
                drum_cooldowns[drum] -= 1

        if cymbal_cooldown > 0:
            cymbal_cooldown -= 1

        # Optional: show webcam preview
        frame_small = cv2.resize(frame, (160, 120))
        frame_small = np.rot90(frame_small)
        frame_surface = pygame.surfarray.make_surface(frame_small)
        screen.blit(frame_surface, (10, 10))

        pygame.display.flip()
        clock.tick(60)

        for event in pygame.event.get():
            if event.type == QUIT:
                cap.release()
                pygame.quit()
                return

if __name__ == "__main__":
    main()
