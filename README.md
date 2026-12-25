# Controle do Braço Robótico (Opção 2 - Interface Web com Sliders)

Interface web local para controlar um braço robótico (4 DOF + garra, 5 servos Hitec HS-422) usando um **Raspberry Pi 4B** e a placa **HW-170 (PCA9685, I2C)**.

## Hardware

- Raspberry Pi 4B
- Placa HW-170 (PCA9685, 16 canais PWM, I2C, endereço padrão `0x40`)
- 5x servos Hitec HS-422
- Fonte externa **5V 5A** (para os servos)

## Ligações (resumo)

### Raspberry Pi ↔ HW-170 (I2C, lógica 3,3V)

| Raspberry Pi 4B | HW-170 |
|---|---|
| 3V3 (pino 1) | VCC |
| GND (pino 6/9/14…) | GND |
| SDA / GPIO2 (pino 3) | SDA |
| SCL / GPIO3 (pino 5) | SCL |

### Fonte 5V 5A ↔ HW-170 (potência dos servos)

| Fonte 5V 5A | HW-170 |
|---|---|
| +5V | V+ (terminal) |
| GND | GND (terminal) **e também** GND do Raspberry Pi (terra comum) |

### Servos

- Canal 0: Base
- Canal 1: Ombro
- Canal 2: Cotovelo
- Canal 3: Punho
- Canal 4: Garra

> Fios típicos do servo: amarelo/laranja = sinal (PWM), vermelho = V+, marrom/preto = GND. Confirme no seu modelo.

## Segurança (importante)

- **Não** alimente os servos pelo pino 5V do Raspberry Pi.
- Use **terra comum** entre fonte, HW-170 e Raspberry Pi.
- `VCC` do HW-170 é a lógica (3,3V). `V+` é a alimentação dos servos (5V da fonte).
- Alguns clones HW-170 não têm proteção efetiva contra inversão de polaridade no terminal. Confira a polaridade antes de ligar.
- Calibre limites em `config.py` antes de movimentos amplos para não forçar a mecânica.
- Teste com **um servo por vez** inicialmente.

## Configuração no Raspberry Pi

1. Habilite o I2C:
   ```bash
   sudo raspi-config
   # Interface Options -> I2C -> Enable
   sudo reboot
   ```

2. Instale ferramentas e verifique se o PCA9685 aparece (`0x40`):
   ```bash
   sudo apt update
   sudo apt install -y i2c-tools python3-venv python3-pip
   i2cdetect -y 1
   ```

3. Crie o ambiente e instale dependências (no diretório do projeto):
   ```bash
   cd "/home/rosimar/Braco Robotico"
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

## Executar

```bash
cd "/home/rosimar/Braco Robotico"
source .venv/bin/activate
python app.py
```

Abra no navegador (mesmo rede):

- No próprio Pi: `http://localhost:8000`
- Em outro dispositivo: `http://<IP_DO_RASPBERRY_PI>:8000`

Para descobrir o IP do Pi:
```bash
hostname -I
```

## Calibração

Edite `config.py` para ajustar por junta:

- `min` / `max`: limites seguros em graus (evita bater na estrutura)
- `pulse_min` / `pulse_max`: faixa de pulso em microssegundos (calibração do servo)
- `home`: posição inicial segura
- `channel`: canal do PCA9685 onde o servo está ligado

Recomendações:
- Comece com limites conservadores (ex.: 20° a 160°).
- Mova uma junta por vez.
- Se o servo "zumbir" no fim de curso, reduza o limite.

## Estrutura

- `app.py` - servidor Flask + API + controle do PCA9685
- `config.py` - mapeamento de juntas/canais/limites
- `templates/index.html` - página da interface
- `static/app.js` - lógica dos sliders (envio com throttle)
- `static/style.css` - estilos

## API (local)

- `GET /api/state` - estado atual e configuração das juntas
- `POST /api/joint` - body: `{ "joint": "base", "angle": 90 }`
- `POST /api/home` - move para posição inicial
- `POST /api/relax` - desliga PWM dos canais (servos soltam; cuidado)

## Observação sobre "Relaxar servos"

O botão "Relaxar servos" remove o sinal PWM. Isso pode fazer o braço **cair por gravidade**. Use com o braço apoiado/seguro.
