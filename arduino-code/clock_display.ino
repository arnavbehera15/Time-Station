#include <TM1637Display.h>
#include <string.h>

TM1637Display display(5, 4);  // CLK = D5, DIO = D4

unsigned long arduinoStart;
char displayMode = 'U';  // Start in uptime mode at power-on.
int currentValue = 0;
int shownValue = -1;
int shownDots = -1;

char msg[16];
byte msgIndex = 0;

bool validMessage(const char *s) {
  if (strlen(s) != 6 || s[1] != ',') return false;

  char mode = s[0];
  if (mode != 'C' && mode != 'S' && mode != 'T' && mode != 'U') return false;

  for (int i = 2; i < 6; i++) {
    if (s[i] < '0' || s[i] > '9') return false;
  }
  return true;
}

int valueFromMessage(const char *s) {
  return (s[2] - '0') * 1000 + (s[3] - '0') * 100 +
         (s[4] - '0') * 10 + (s[5] - '0');
}

void showNow() {
  int valueToShow = currentValue;

  if (displayMode == 'U') {
    // Uptime is calculated by the Arduino from its own power-on time.
    unsigned long elapsed = (millis() - arduinoStart) / 1000UL;
    unsigned long hours = (elapsed / 3600UL) % 100;
    unsigned long minutes = (elapsed % 3600UL) / 60UL;
    valueToShow = hours * 100 + minutes;
  }

  int dots = ((millis() / 500) % 2 == 0) ? 0x40 : 0x00;
  if (valueToShow != shownValue || dots != shownDots) {
    display.showNumberDecEx(valueToShow, dots, true);
    shownValue = valueToShow;
    shownDots = dots;
  }
}

void setup() {
  Serial.begin(9600);
  display.setBrightness(1);
  arduinoStart = millis();
  showNow();
}

void loop() {
  while (Serial.available() > 0) {
    char c = Serial.read();

    if (c == '\r') continue;

    if (c == '\n') {
      msg[msgIndex] = '\0';
      if (validMessage(msg)) {
        displayMode = msg[0];
        if (displayMode != 'U') {
          currentValue = valueFromMessage(msg);
        }
        showNow();
      }
      msgIndex = 0;
    } else {
      if (msgIndex < sizeof(msg) - 1) {
        msg[msgIndex++] = c;
      } else {
        msgIndex = 0;  // Discard overflow.
      }
    }
  }

  static unsigned long lastColonToggle = 0;
  if (millis() - lastColonToggle >= 500) {
    lastColonToggle = millis();
    showNow();
  }
}
