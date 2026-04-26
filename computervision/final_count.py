import cv2
import mediapipe as mp
import pygame
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

pygame.mixer.init()

sounds = [
    pygame.mixer.Sound("#fa.WAV"),#0
    pygame.mixer.Sound("la.WAV"),#1
    pygame.mixer.Sound("re.WAV"),#2
    pygame.mixer.Sound("#do.WAV"),#3
    pygame.mixer.Sound("#sol.WAV"),#4
    pygame.mixer.Sound("si.WAV"),#5

]

def is_finger_down(landmarks, finger_tip, finger_mcp):
    return landmarks[finger_tip].y > landmarks[finger_mcp].y

cap = cv2.VideoCapture(0)

with mp_hands.Hands(min_detection_confidence=0.5, min_tracking_confidence=0.5,max_num_hands=2 ) as hands:
    finger_state= [False] * 10

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break   
        frame = cv2.flip(frame, 1)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb_frame)

        if results.multi_hand_landmarks:
            for h, hand_landmarks in enumerate(results.multi_hand_landmarks):
                mp_drawing.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

                # Obtener si es mano derecha o izquierda
                hand_label = results.multi_handedness[h].classification[0].label
                # hand_label será "Right" o "Left"
                hand_offset = 0 if hand_label == "Left" else 5

                finger_tips = [ 4,8, 12, 16,20]
                finger_mcps = [3, 5,  9, 13, 17]

                for i in range(5):
                    finger_index = i + hand_offset  # ahora basado en la mano real
                    if is_finger_down(hand_landmarks.landmark, finger_tips[i], finger_mcps[i]):
                        if not finger_state[finger_index]:
                            # Puedes usar sounds diferentes por mano si quieres
                            sounds[i].play()
                            print(f"{'Derecha' if hand_label == 'Right' else 'Izquierda'} - Dedo {i+1} bajó")
                            if i+1==1:
                                print("pulgar")
                            elif i+1==2:
                                print("indice")
                            elif i+1==3:
                                print("medio")
                            elif i+1==4:
                                print("anular")
                            elif i+1==5:
                                print("meñique")
                            finger_state[finger_index] = True
                    else:
                        finger_state[finger_index] = False
        
        cv2.imshow('Hand detection', frame)
        if cv2.waitKey(1) & 0xFF == 27:
            break
cap.release()
cv2.destroyAllWindows()
