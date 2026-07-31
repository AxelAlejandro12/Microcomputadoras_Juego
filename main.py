from machine import Pin, PWM, ADC, UART
from utime import sleep
import array
import urandom

# --- CONFIGURACIÓN UART PARA BLUETOOTH ---
# UART1: TX=GPIO4, RX=GPIO5. Baudrate 9600.
bluetooth_uart = UART(1, baudrate=9600, tx=Pin(4), rx=Pin(5))
# --- FIN CONFIGURACIÓN UART PARA BLUETOOTH ---

global button_start
button_start = False

# Sound
FAIL = 50
WIN = 1000
GREEN = 300
BLUE = 400
RED = 500

# Frecuencias Musicales (ejemplo)
NOTE_C4 = 262
NOTE_D4 = 294
NOTE_E4 = 330
NOTE_F4 = 349
NOTE_G4 = 392
NOTE_A4 = 440
NOTE_B4 = 494
NOTE_C5 = 523

# Longitud de la secuencia de juego.
# INICIO: 5 movimientos. Se modifica por comandos Bluetooth.
global SEQ_LONG
SEQ_LONG = 5

# --- CONFIGURACIÓN ADC/POTENCIÓMETRO ---
# Configuración del Potenciómetro para Control de Dificultad
pot = ADC(Pin(26)) # GP26 es ADC0
# --- FIN CONFIGURACIÓN ADC/POTENCIÓMETRO ---

# LEDs config - Usando Pin.OUT para control digital (ON/OFF)
led_green = Pin(15, Pin.OUT)
led_blue = Pin(14, Pin.OUT)
led_red = Pin(13, Pin.OUT)

# Lista para manejar los LEDs fácilmente en bucles (IMPORTANTE para los efectos)
ALL_LEDS = [led_green, led_blue, led_red]

# Push Button config
pb_red = Pin(16, Pin.IN, Pin.PULL_DOWN)
pb_blue = Pin(17, Pin.IN, Pin.PULL_DOWN)
pb_green = Pin(18, Pin.IN, Pin.PULL_DOWN)

# Buzzer config
buzzer = PWM(Pin(11, Pin.OUT))
buzzer.duty_u16(0)

# --- FUNCIÓN PARA PROCESAR COMANDOS BLUETOOTH ---
def check_bluetooth_commands():
    """Revisa el UART1 y cambia SEQ_LONG según el comando recibido."""
    global SEQ_LONG 
    
    if bluetooth_uart.any():
        try:
            # Lee un solo carácter y lo convierte a mayúsculas
            command = bluetooth_uart.read(1).decode().strip().upper() 
            new_seq_long = SEQ_LONG
            
            if command == 'A':
                new_seq_long = 7
                print("BT: Comando 'A' recibido. Secuencia configurada a 7 movimientos.")
            elif command == 'T':
                new_seq_long = 10
                print("BT: Comando 'T' recibido. Secuencia configurada a 10 movimientos.")
            elif command == 'S':
                new_seq_long = 15
                print("BT: Comando 'S' recibido. Secuencia configurada a 15 movimientos.")
            else:
                # Comando no válido, enviar mensaje de error (opcional)
                bluetooth_uart.write(f"Comando '{command}' no valido. Use A, T, S.\n".encode())
            
            # Si el valor ha cambiado, actualiza y envía confirmación
            if new_seq_long != SEQ_LONG:
                SEQ_LONG = new_seq_long
                bluetooth_uart.write(f"Secuencia cambiada a {SEQ_LONG} movimientos.\n".encode())
                
        except Exception as e:
            print(f"Error al procesar BT: {e}")
# --- FIN FUNCIÓN PARA PROCESAR COMANDOS BLUETOOTH ---


# --- NUEVA FUNCIÓN DE TIEMPO/DIFICULTAD ---
def getSequenceSpeed():
    """Lee el potenciómetro (0-65535) y lo mapea a un valor de pausa para la secuencia."""
    adc_value = pot.read_u16()
    
    # Pausa Mínima (Difícil/Rápido): 0.15 segundos
    # Pausa Máxima (Fácil/Lento): 0.65 segundos
    MIN_PAUSE = 0.15
    MAX_PAUSE = 0.65
    RANGE = MAX_PAUSE - MIN_PAUSE
    MAX_ADC = 65535.0
    
    # Escalar: (Valor_ADC / Max_ADC) * Rango_Pausa + Pausa_Min
    pause_time = (adc_value / MAX_ADC) * RANGE + MIN_PAUSE
    
    return pause_time
# --- FIN NUEVA FUNCIÓN DE TIEMPO/DIFICULTAD ---

# Función Auxiliar para tocar una nota (MODIFICADO)
def play_note(freq, duration):
    # La duración de la nota sigue siendo 'duration' (para música/efectos)
    buzzer.freq(freq)
    buzzer.duty_u16(32768)
    sleep(duration)
    buzzer.duty_u16(0)
    sleep(0.02) # Pequeña pausa entre notas

# --- NUEVAS FUNCIONES DE SONIDO (SIN CAMBIOS) ---

def playMozartWin():
    """Toca un fragmento de la Marcha Turca."""
    tempo = 0.15 # Duración básica de la nota
    
    # Do4 - Re4 - Mi4 - Fa4
    play_note(NOTE_C4, tempo)
    play_note(NOTE_D4, tempo)
    play_note(NOTE_E4, tempo)
    play_note(NOTE_F4, tempo)
    
    # Sol4 - Fa4 - Mi4 - Re4
    play_note(NOTE_G4, tempo)
    play_note(NOTE_F4, tempo)
    play_note(NOTE_E4, tempo)
    play_note(NOTE_D4, tempo)
    
    # Do5 (más alto)
    play_note(NOTE_C5, tempo * 2) 
    
    # Llama también al barrido de LEDs para la victoria
    ledSweepWin(repetitions=2)


def playFailSound():
    """Toca el clásico sonido descendente de derrota."""
    tempo = 0.25
    
    # Fa4 - Mi4 - Re4 - Do4
    play_note(NOTE_F4, tempo)
    play_note(NOTE_E4, tempo)
    play_note(NOTE_D4, tempo)
    
    # Nota final más baja y larga (Fa2 - aprox. 87 Hz)
    play_note(87, tempo * 2) 
    
    # Llama también al parpadeo de LEDs para la derrota
    ledFlashFail(repetitions=5)

# --- FIN NUEVAS FUNCIONES DE SONIDO ---

# Beep depending on color (MODIFICADO para usar la velocidad)
def beepColor(color):
    # Obtener la duración de la pausa/nota según el potenciómetro
    pause = getSequenceSpeed()
    
    sleep(pause) # Pausa antes de la nota
    buzzer.freq(color)
    ledOn(color)
    buzzer.duty_u16(32768) 
    sleep(pause) # Duración del beep
    ledOff(color)
    buzzer.duty_u16(0)

# Turn LED on (Usando valor digital)
def ledOn(color):
    if color == GREEN:
        led_green.value(1) 
    elif color == BLUE:
        led_blue.value(1)
    elif color == RED:
        led_red.value(1)

# Turn LED off (Usando valor digital)
def ledOff(color):
    if color == GREEN:
        led_green.value(0) 
    elif color == BLUE:
        led_blue.value(0)
    elif color == RED:
        led_red.value(0)

# El resto del código se mantiene igual...

# Beep frequency (FUNCIÓN NO USADA EN JUEGO PRINCIPAL, MODIFICADA)
def beep(frequency):
    pause = getSequenceSpeed()
    buzzer.freq(frequency)
    buzzer.duty_u16(32768) 
    sleep(pause) # Usa la pausa de dificultad
    buzzer.duty_u16(0)

# Win beep (FUNCIÓN YA NO USADA, MODIFICADA)
def beepWin():
    pause = getSequenceSpeed()
    buzzer.freq(700)
    buzzer.duty_u16(32768) 
    sleep(pause / 2) # Usa la pausa de dificultad
    buzzer.freq(1000)
    buzzer.duty_u16(32768) 
    sleep(pause) # Usa la pausa de dificultad
    buzzer.duty_u16(0)

def turnAllOff():
    """Apaga todos los LEDs."""
    for led in ALL_LEDS:
        led.value(0)

def ledSweepWin(repetitions=2):
    """Realiza un barrido secuencial de los LEDs."""
    for _ in range(repetitions):
        # Barrido hacia adelante (Green -> Blue -> Red)
        for led in ALL_LEDS:
            turnAllOff()
            led.value(1)
            sleep(0.1)
        
        # Barrido hacia atrás (Red -> Blue -> Green)
        for led in reversed(ALL_LEDS):
            turnAllOff()
            led.value(1)
            sleep(0.1)
    turnAllOff()

def ledFlashFail(repetitions=5):
    """Parpadea todos los LEDs simultáneamente."""
    for _ in range(repetitions):
        # Encender todos
        for led in ALL_LEDS:
            led.value(1)
        sleep(0.15)
        # Apagar todos
        turnAllOff()
        sleep(0.15)

# Play Simon Says sequence (SIN CAMBIOS, usa beepColor)
def playSequence(seq):
    for x in seq:
        beepColor(x)

# Return pressed push button
def buttonPressed():
    while True:
        if pb_green.value() == 1:
            return GREEN
        elif pb_blue.value() == 1:
            return BLUE
        elif pb_red.value() == 1:
            return RED
        
# Generate a random Simon Says sequence (Usa la SEQ_LONG global)
def generateNewSequence():
    global SEQ_LONG
    # Crea e inicializa un array con la longitud actual de SEQ_LONG
    sequence = [0]*SEQ_LONG
    for x in range(SEQ_LONG):
        sequence[x] = elements[urandom.randint(0, 2)]
    return sequence

# Hadler function to catch IRQ (green led button pushed)
def button_handler(pin):
    global button_start
    if pb_green.value() == 1:
        button_start = True
    sleep(0.01)

# Wait for player to push green led button to start new game (MODIFICADO)
def waitForPlayer():
    global button_start, SEQ_LONG
    button_start = False
    # Reinicia la interrupción para el botón verde
    pb_green.irq(trigger=Pin.IRQ_RISING, handler=button_handler)
    
    while True:
        # 1. Muestra el estado actual de la secuencia
        print(f"Esperando: presiona el botón verde para iniciar. Dificultad actual: {SEQ_LONG} movimientos.")
        
        # 2. Revisa y procesa comandos Bluetooth (¡NUEVO!)
        check_bluetooth_commands() 
        
        # 3. Muestra el parpadeo de espera
        led_green.value(1)
        sleep(.1)
        led_green.value(0)
        sleep(.1)
        led_green.value(1)
        sleep(.1)
        led_green.value(0)
        sleep(1)
        
        # 4. Verifica si el botón fue presionado
        if button_start == True:
            print(f"Iniciando nuevo juego con {SEQ_LONG} movimientos... ¡Buena suerte!")
            return True

# Possible LEDs colors (and sounds)
elements = [GREEN, BLUE, RED]

# Main

while True:
    
    # Wait for player to push green led button to start new game
    waitForPlayer()
    
    # Generate new game sequence (usa el SEQ_LONG que pudo ser cambiado por BT)
    sequence = generateNewSequence()

    x=0
    while x<len(sequence):
        seq = sequence[:(x+1)]
        sleep(1)
        playSequence(seq)
        y=0
        while y<=x:
            button_pressed = buttonPressed()
            if button_pressed == sequence[y]:
                y=y+1
                beepColor(button_pressed)
            else:
                # Llama a la nueva función de sonido de derrota
                playFailSound() 
                x=99
                break
        x=x+1

    # --- SECCIÓN DE RESULTADO MODIFICADA FINAL ---
    if x >= 99:
        print ("Game Over :(")
        # El efecto visual ya está incluido en playFailSound()
    else:
        print ("¡Ganaste! (Terminaste la secuencia de {} movimientos)".format(SEQ_LONG))
        sleep(.5)
        # Llama a la nueva función de música de victoria
        playMozartWin() 
        # El efecto visual ya está incluido en playMozartWin()
    # --- FIN SECCIÓN DE RESULTADO MODIFICADA FINAL ---