# Resumo do Projeto - Braço Robótico (Raspberry Pi 4B)

## Hardware
- Raspberry Pi 4B
- Placa HW-170 (PCA9685, I2C, endereço 0x40)
- 5 servos Hitec HS-422
- Fonte externa 5V 5A (V+ do HW-170)

## Canais Servos (PCA9685)
- Canal 0: Base
- Canal 1: Ombro
- Canal 2: Cotovelo
- Canal 3: Punho
- Canal 4: Garra

## Arquivos do Projeto
- `app.py` - Servidor Flask + API + controle PCA9685
- `config.py` - Configurações (juntas, limites)
- `templates/index.html` - Interface web
- `static/app.js` - JavaScript da interface
- `static/style.css` - Estilos

## Como Iniciar (sempre)
```bash
cd "/home/rosimar/Braco Robotico"
source .venv/bin/activate
python app.py
```
Acessar: `http://192.168.0.254:8000`

## Endpoints da API
- `GET /` - Interface web
- `GET /api/state` - Estado atual das juntas
- `POST /api/joint` - `{ "joint": "base", "angle": 90 }`
- `POST /api/home` - Movimento suave para Home
- `POST /api/relax` - Desliga PWM dos servos
- `POST /api/robot/shutdown` - Move para Home e relaxa servos (desliga robô, Pi fica ligado)
- `GET /api/health` - Status do hardware

## Funcionalidades Implementadas
1. ✅ Controle por interface web (sliders)
2. ✅ Movimento suave para Home (passo a passo, não pula)
3. ✅ Sliders atualizam automaticamente (polling 500ms)
4. ✅ Desligamento seguro do robô (Home + relax, Pi fica ligado)
5. ✅ Zona morta nos limites de junta (configurável em config.py)
6. ✅ Manter posição ao soltar manete (não volta ao centro)

## Configurações Importantes (config.py)
- `JOINTS[...].min/max` - limites seguros por junta
- `PWM_FREQUENCY` - frequência do sinal PWM
- `I2C_ADDRESS` - endereço I2C do PCA9685

## Comandos Úteis
```bash
# Verificar estado das juntas
curl http://localhost:8000/api/state | python3 -m json.tool

# Parar servidor
pkill -f "python app.py"
```

## Próximos Passos Sugeridos
- Ajustar `min`/`max` em `config.py` após calibrar limites físicos
- Ajustar `PWM_FREQUENCY` se necessário
- Criar serviço systemd para iniciar automaticamente