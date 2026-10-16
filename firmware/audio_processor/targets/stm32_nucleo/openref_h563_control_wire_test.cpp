#include <Arduino.h>

#if defined(OPENREF_H563_CONTROL_WIRE_TEST) && defined(STM32H563xx)

static uint32_t next_edge_ms;
static uint32_t transitions;
static bool asserted;

static void set_request(bool active)
{
    HAL_GPIO_WritePin(GPIOE, GPIO_PIN_13, active ? GPIO_PIN_RESET : GPIO_PIN_SET);
    asserted = active;
    transitions++;
    Serial.print("OPENREF_CONTROL_WIRE_TEST request=");
    Serial.print(active ? "asserted" : "released");
    Serial.print(" transitions=");
    Serial.println(transitions);
}

void setup()
{
    Serial.begin(115200);
    delay(500);
    __HAL_RCC_GPIOE_CLK_ENABLE();
    HAL_GPIO_WritePin(GPIOE, GPIO_PIN_13, GPIO_PIN_SET);
    GPIO_InitTypeDef gpio = {};
    gpio.Pin = GPIO_PIN_13;
    gpio.Mode = GPIO_MODE_OUTPUT_OD;
    gpio.Pull = GPIO_PULLUP;
    gpio.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(GPIOE, &gpio);
    Serial.println("OPENREF_CONTROL_WIRE_TEST target=H563 boot reset_input=NRST request=D3/PE13 status=armed");
    next_edge_ms = millis() + 2000u;
}

void loop()
{
    if ((int32_t)(millis() - next_edge_ms) < 0) return;
    set_request(!asserted);
    next_edge_ms = millis() + (asserted ? 200u : 800u);
}

#endif
