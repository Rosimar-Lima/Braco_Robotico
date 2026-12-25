#!/bin/bash
# ============================================================================
#  SCRIPT DE REINICIALIZAÇÃO DO BRACO ROBOTICO
# ============================================================================

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # Sem Cor

echo ""
echo "================================================"
echo "  REINICIANDO BRACO ROBOTICO"
echo "================================================"
echo ""

# Step 1: Matar servidor atual
echo -e "${YELLOW}[Step 1]${NC} Matando servidor Flask atual..."
pkill -9 -f "python app.py" 2>/dev/null || true
sleep 2
echo -e "${GREEN}✓${NC} Servidor antigo encerrado"
echo ""

# Step 2: Verificar se matou direito
echo -e "${YELLOW}[Step 2]${NC} Verificando processos..."
PROCESSOS=$(ps aux | grep "[p]ython /home" | wc -l)
if [ "$PROCESSOS" -eq 0 ]; then
    echo -e "${GREEN}✓${NC} Nenhum processo Python do app.py em execução"
else
    echo -e "${RED}✗${NC} Ainda há processos ativos, tentando força..."
    pkill -9 python
    sleep 2
fi
echo ""

# Step 3: Reiniciar servidor com nova configuração
echo -e "${YELLOW}[Step 3]${NC} Iniciando servidor Flask com novas configurações..."
cd /home/rosimar/Braco\ Robotico
source .venv/bin/activate
nohup python app.py > /tmp/app.log 2>&1 &
sleep 3

# Verificar se subiu
if curl -s http://localhost:8000/api/health > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} Servidor iniciado com sucesso!"
else
    echo -e "${RED}✗${NC} Servidor não respondeu. Verifique /tmp/app.log"
    echo "Conteúdo do log:"
    tail -20 /tmp/app.log
    exit 1
fi
echo ""

# Step 4: Verificar configurações carregadas
echo -e "${YELLOW}[Step 4]${NC} Verificando configurações da garra..."
GARRA_MIN=$(curl -s http://localhost:8000/api/state | python3 -c "import sys,json; d=json.load(sys.stdin); [print(d['joints'][i]['min']) for i,j in enumerate(d['joints']) if j['name']=='garra'][0]")
GARRA_MAX=$(curl -s http://localhost:8000/api/state | python3 -c "import sys,json; d=json.load(sys.stdin); [print(d['joints'][i]['max']) for i,j in enumerate(d['joints']) if j['name']=='garra'][0]")

echo -e "  Minimo da garra: ${GARRA_MIN}"
echo -e "  Maximo da garra: ${GARRA_MAX}"

if [ "$GARRA_MIN" = "70" ] && [ "$GARRA_MAX" = "120" ]; then
    echo -e "${GREEN}✓${NC} Configuracoes da garra corretas (min=70, max=120)"
else
    echo -e "${YELLOW}⚠${NC} Configuracoes diferentes do esperado"
fi
echo ""

# Step 5: Testar movimento da garra
echo -e "${YELLOW}[Step 5]${NC} Testando movimento da garra..."
echo -e "  Testando garra -> 70 (minimo):"
RESULT=$(curl -s -X POST http://localhost:8000/api/joint -H "Content-Type: application/json" -d '{"joint": "garra", "angle": 70}')
echo -e "  ${RESULT}"
echo ""

echo -e "${GREEN}================================================"
echo -e "  REINICIALIZACAO CONCLUIDA!"
echo -e "================================================"
echo -e "  Acesse: http://localhost:8000"
echo -e "  ou ${NC}http://<IP_DO_PI>:8000${NC}"
echo -e "================================================"
echo -e ""