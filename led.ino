/*
  Finger Controlled LED Lights
  Controls 5 LEDs based on finger detection from Python/MediaPipe
  
  Connections:
  - LED 1 (Thumb)   → Pin 2
  - LED 2 (Index)   → Pin 3  
  - LED 3 (Middle)  → Pin 4
  - LED 4 (Ring)    → Pin 5
  - LED 5 (Pinky)   → Pin 6
  - All LEDs via 220Ω resistors to GND
*/

// LED pin definitions
const int thumbLED = 2;    // Thumb finger
const int indexLED = 3;    // Index finger
const int middleLED = 4;   // Middle finger
const int ringLED = 5;     // Ring finger
const int pinkyLED = 6;    // Pinky finger

// Array for easier looping

/*
  Finger Controlled LED Lights - CORRECTED
  LED ON when finger UP (1), OFF when finger DOWN (0)
*/

const int ledPins[] = {2, 3, 4, 5, 6};
const int numLeds = 5;
String data = "";

void setup() {
  Serial.begin(9600);
  for (int i = 0; i < numLeds; i++) {
    pinMode(ledPins[i], OUTPUT);
    digitalWrite(ledPins[i], LOW);  // Start with all LEDs OFF
  }
  
  // Blink to show ready
  for (int j = 0; j < 2; j++) {
    for (int i = 0; i < numLeds; i++) digitalWrite(ledPins[i], HIGH);
    delay(300);
    for (int i = 0; i < numLeds; i++) digitalWrite(ledPins[i], LOW);
    delay(300);
  }
}

void loop() {
  if (Serial.available() > 0) {
    data = Serial.readStringUntil('\n');
    data.trim();
    
    if (data.length() > 0) {
      // Parse comma-separated values
      int values[5] = {0, 0, 0, 0, 0};
      int index = 0;
      char dataArray[50];
      data.toCharArray(dataArray, 50);
      
      char* token = strtok(dataArray, ",");
      
      while (token != NULL && index < 5) {
        values[index] = atoi(token);
        index++;
        token = strtok(NULL, ",");
      }
      
      // Control LEDs: 1 = ON, 0 = OFF
      for (int i = 0; i < numLeds; i++) {
        if (values[i] == 1) {
          digitalWrite(ledPins[i], HIGH);  // Turn ON
        } else {
          digitalWrite(ledPins[i], LOW);   // Turn OFF
        }
      }
    }
  }
}