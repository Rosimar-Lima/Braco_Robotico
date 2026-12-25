#!/bin/bash
# ============================================================================
#  LIGAR ROBO - Inicia o servidor Flask para controle web
# ============================================================================

cd "/home/rosimar/Braco Robotico"

echo "================================================"
echo "  LIGANDO BRAÇO ROBÓTICO"
echo "================================================"
echo ""

# 1. Ativar ambiente virtual
echo "[1/3] Ativando ambiente virtual..."
source .venv/bin/activate

# 2. Parar qualquer instância antiga do Flask
echo "[2/3] Parando instâncias antigas..."
pkill -f "python app.py" 2>/dev/null || true
sleep 1

# 3. Iniciar o servidor
echo "[3/3] Iniciando servidor..."
nohup python app.py > /tmp/app.log 2>&1 &
sleep 3

# Verificar se subiu
if curl -s http://localhost:8000/api/health > /dev/null 2>&1; then
    echo ""
    echo "================================================"
    echo "  SERVIDOR INICIADO COM SUCESSO!"
    echo "================================================"
    echo ""
    echo "  Acesse: http://localhost:8000"
    echo "  Ou em outro dispositivo: http://<IP_DO_PI>:8000"
    echo ""
    echo "  Controles:"
    echo "    - Sliders na interface web (5 juntas: base, ombro, cotovelo, punho, garra)"
    echo "    - Botao Home: move suavemente para posicao inicial"
    echo "    - Botao Relax: desliga PWM dos servos"
    echo "    - Botao Desligar robo: vai para Home e para servos"
    echo ""
    echo "  Para desligar o servidor: Ctrl+C ou feche este terminal"
    echo ""
else
    echo ""
    echo "  ERRO: Servidor nao respondeu. Verifique /tmp/app.log"
    echo ""
fi