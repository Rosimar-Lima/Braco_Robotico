import atexit
import threading
import time
import traceback

from flask import Flask, jsonify, render_template, request

from config import CHANNELS, I2C_ADDRESS, JOINT_ORDER, JOINTS, PWM_FREQUENCY

try:
    from adafruit_servokit import ServoKit
except Exception as e:  # ImportError ou erro de ambiente
    ServoKit = None
    _import_error = e
else:
    _import_error = None

app = Flask(__name__)
lock = threading.Lock()

kit = None
init_error = None
state = {}  # joint -> current angle


def clamp(value, min_value, max_value):
    return max(min_value, min(max_value, value))


def init_hardware():
    global kit, state, init_error
    if ServoKit is None:
        raise RuntimeError(
            "Biblioteca adafruit-circuitpython-servokit não disponível. "
            "Instale as dependências (veja README.md). "
            f"Erro original: {_import_error}"
        )

    try:
        kit = ServoKit(channels=CHANNELS, address=I2C_ADDRESS, frequency=PWM_FREQUENCY)

        # Configura o pulso de cada servo e aplica a posição inicial segura.
        for name in JOINT_ORDER:
            joint = JOINTS[name]
            ch = joint["channel"]
            kit.servo[ch].set_pulse_width_range(joint["pulse_min"], joint["pulse_max"])
            angle = clamp(joint["home"], joint["min"], joint["max"])
            kit.servo[ch].angle = angle
            state[name] = angle
        init_error = None
    except Exception as e:
        kit = None
        init_error = str(e)
        raise


def ensure_hardware():
    if kit is None:
        detail = f" Detalhe: {init_error}" if init_error else ""
        raise RuntimeError(
            "Hardware PCA9685 não inicializado. Verifique ligações I2C (SDA/SCL), "
            "alimentação/lógica do HW-170, terra comum e se o endereço 0x40 aparece no "
            "i2cdetect -y 1." + detail
        )


def get_state_payload():
    return {
        "joints": [
            {
                "name": name,
                "label": JOINTS[name]["label"],
                "channel": JOINTS[name]["channel"],
                "min": JOINTS[name]["min"],
                "max": JOINTS[name]["max"],
                "home": JOINTS[name]["home"],
                "angle": state.get(name, JOINTS[name]["home"]),
            }
            for name in JOINT_ORDER
        ]
    }


def move_joint(name, angle):
    ensure_hardware()
    if name not in JOINTS:
        raise ValueError(f"Junta desconhecida: {name}")
    joint = JOINTS[name]
    angle = clamp(float(angle), joint["min"], joint["max"])
    angle = round(angle, 1)
    ch = joint["channel"]
    with lock:
        kit.servo[ch].angle = angle
        state[name] = angle
    return angle


def move_home():
    result = {}
    for name in JOINT_ORDER:
        result[name] = move_joint(name, JOINTS[name]["home"])
    return result


def move_home_smooth():
    """Move todas as juntas gradualmente para a posição home, com passo limitado.
    Bloqueante: só retorna quando todas as juntas chegarem ao destino."""
    step = 1.0      # graus máximos por iteração (menor = mais suave e lento)
    delay = 0.08    # segundos entre iterações (maior = mais suave e lento)

    result = {}
    for name in JOINT_ORDER:
        result[name] = state.get(name, JOINTS[name]["home"])

    # Loop até todas chegarem ao home
    max_iterations = 500  # segurança contra loop infinito
    for _ in range(max_iterations):
        all_done = True
        for name in JOINT_ORDER:
            target = JOINTS[name]["home"]
            cur = result[name]
            diff = target - cur
            if abs(diff) > 0.5:
                all_done = False
                move = step if diff > 0 else -step
                new_angle = round(cur + move, 1)
                new_angle = clamp(new_angle, JOINTS[name]["min"], JOINTS[name]["max"])
                try:
                    applied = move_joint(name, new_angle)
                    result[name] = applied
                except Exception as e:
                    print(f"Erro ao mover {name} para home suave: {e}")
            else:
                # Ajuste final exato
                if abs(cur - target) > 0.1:
                    try:
                        applied = move_joint(name, target)
                        result[name] = applied
                    except Exception as e:
                        print(f"Erro ao ajustar final {name} para home suave: {e}")
                        result[name] = target
                else:
                    result[name] = target
        if all_done:
            break
        time.sleep(delay)

    return result


def relax_all():
    ensure_hardware()
    # Desliga o sinal PWM dos canais usados (o servo fica "solto").
    # Atenção: o braço pode cair por gravidade.
    with lock:
        for name in JOINT_ORDER:
            ch = JOINTS[name]["channel"]
            kit.servo[ch].angle = None
    return {"relaxed": True}


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/state")
def api_state():
    return jsonify(get_state_payload())


@app.post("/api/joint")
def api_joint():
    data = request.get_json(silent=True) or {}
    name = data.get("joint")
    angle = data.get("angle")
    if name is None or angle is None:
        return jsonify({"error": "Informe 'joint' e 'angle'."}), 400
    if name not in JOINTS:
        return jsonify({"error": f"Junta desconhecida: {name}"}), 400
    try:
        applied = move_joint(name, angle)
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    return jsonify({"ok": True, "joint": name, "angle": applied})


@app.post("/api/home")
def api_home():
    # Movimento suave para home: bloqueante, garante que as juntas cheguam ao destino
    try:
        result = move_home_smooth()
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    return jsonify({"ok": True, "angles": result})


@app.post("/api/relax")
def api_relax():
    try:
        result = relax_all()
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    return jsonify({"ok": True, **result})


@app.post("/api/robot/shutdown")
def api_robot_shutdown():
    """Desliga o robô com segurança: move para Home e depois relaxa os servos.
    O Raspberry Pi permanece ligado."""
    try:
        # 1. Move suavemente para a posição Home
        result = move_home_smooth()
        # 2. Relaxa os servos (desliga PWM)
        relax_result = relax_all()
        return jsonify({
            "ok": True,
            "message": "Robô desligado com segurança",
            "home_angles": result,
            "relaxed": relax_result.get("relaxed", False)
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.get("/api/health")
def api_health():
    return jsonify({
        "ok": True,
        "hardware": kit is not None,
        "address": hex(I2C_ADDRESS),
        "init_error": init_error,
    })


def _shutdown():
    # Não desliga PWM automaticamente no encerramento: o braço pode cair.
    pass


atexit.register(_shutdown)


if __name__ == "__main__":

    try:
        init_hardware()
        print(f"Hardware PCA9685 inicializado (endereço {hex(I2C_ADDRESS)}).")
    except Exception as e:
        init_error = str(e)
        print("AVISO: não foi possível inicializar o PCA9685.")
        print(f"Detalhe: {init_error}")
        print("O servidor web vai iniciar mesmo assim para diagnóstico.")
        print("Verifique: I2C habilitado, fios SDA/SCL/VCC/GND, terra comum,")
        print("alimentação/lógica do HW-170 e se o endereço aparece em: i2cdetect -y 1")

    # host 0.0.0.0 permite acesso pela rede local (celular/PC)
    app.run(host="0.0.0.0", port=8000, debug=False)