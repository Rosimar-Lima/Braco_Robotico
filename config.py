# Configuração do braço robótico (HW-170 / PCA9685)
# Ajuste os limites após calibrar para evitar forçar a mecânica.

PWM_FREQUENCY = 50
I2C_ADDRESS = 0x40
CHANNELS = 16  # PCA9685 tem 16 canais

# Mapeamento das juntas.
# - channel: canal no PCA9685 (0-15)
# - min/max: limites seguros em graus (AJUSTE após calibrar!)
# - pulse_min/pulse_max: largura de pulso em us (calibração do servo)
# - home: posição inicial segura
JOINTS = {
    "base": {
        "label": "Base",
        "channel": 0,
        "min": 10,
        "max": 170,
        "pulse_min": 500,
        "pulse_max": 2500,
        "home": 90,
    },
    "ombro": {
        "label": "Ombro",
        "channel": 1,
        "min": 10,
        "max": 180,
        "pulse_min": 500,
        "pulse_max": 2500,
        "home": 170,
    },
    "cotovelo": {
        "label": "Cotovelo",
        "channel": 4,
        "min": 10,
        "max": 170,
        "pulse_min": 500,
        "pulse_max": 2500,
        "home": 80,
    },
    "punho": {
        "label": "Punho",
        "channel": 5,
        "min": 10,
        "max": 170,
        "pulse_min": 500,
        "pulse_max": 2500,
        "home": 10,
    },
    "garra": {
        "label": "Garra",
        "channel": 8,
        "min": 70,
        "max": 120,
        "pulse_min": 500,
        "pulse_max": 2500,
        "home": 110,
    },
}

# Ordem de exibição na interface
JOINT_ORDER = ["base", "ombro", "cotovelo", "punho", "garra"]