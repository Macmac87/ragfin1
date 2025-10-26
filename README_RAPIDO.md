# 🚀 RAGFIN1 - Inicio Rápido

## ✅ INSTALACIÓN (Una sola vez)

```bash
# 1. Crear entorno virtual
python -m venv venv

# 2. Activar entorno virtual
venv\Scripts\activate

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Configurar variables
copy .env.example .env
notepad .env
# Cambiar TEST_MODE=false a TEST_MODE=true
```

## 🎮 INICIAR RAGFIN1

### Opción 1: Script automático (Más fácil)
Doble clic en: `start.bat`

### Opción 2: Manual
```bash
venv\Scripts\activate
set TEST_MODE=true
python main.py
```

## 🌐 USAR LA API

Abre tu navegador en:
- **Docs:** http://localhost:8000/docs
- **Health:** http://localhost:8000/health

## ❓ PROBLEMAS

**Error: "Module not found"**
```bash
venv\Scripts\activate
pip install -r requirements.txt
```

**Error: "ANTHROPIC_API_KEY"**
- Edita `.env`
- Asegúrate que `TEST_MODE=true`

**Puerto 8000 ocupado**
```bash
netstat -ano | findstr :8000
# Mata el proceso o usa otro puerto
```

## 📚 MÁS INFO

Lee: `LEEME.md` y `QUICKSTART.md`

---

**RAGFIN1** - Listo para usar 🎯
