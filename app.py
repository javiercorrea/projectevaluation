import streamlit as st
import pandas as pd
import numpy_financial as npf
import yaml
import os

# ==========================================
# CONFIGURACIÓN Y CARGA DE YAML
# ==========================================
st.set_page_config(page_title="Simulador Universal", layout="wide")

@st.cache_data
def load_config(file_path="config.yaml"):
    if not os.path.exists(file_path):
        st.error(f"No se encontró el archivo {file_path}. Por favor, créalo en la misma carpeta.")
        st.stop()
    with open(file_path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)

config = load_config("kids1.yaml")
meta = config.get("metadata", {})
fin = config.get("financing", {})
drivers_config = config.get("drivers", [])
scenarios = config.get("scenarios", [])
items = config.get("items", [])

st.title(f"📊 Simulador: {meta.get('project_name', 'Proyecto Sin Nombre')}")
st.markdown("Ajusta las variables operativas en el panel lateral. El modelo recalculará el flujo de caja automáticamente.")

# ==========================================
# GESTIÓN DE ESTADO (DRIVERS)
# ==========================================
# Inicializar variables de tracción en session_state
for driver in drivers_config:
    if driver['id'] not in st.session_state:
        st.session_state[driver['id']] = driver['default']

# ==========================================
# BARRA LATERAL: ESCENARIOS
# ==========================================
st.sidebar.header("🚀 Cargar Escenario Rápido")
if scenarios:
    cols = st.sidebar.columns(len(scenarios))
    for idx, scenario in enumerate(scenarios):
        if cols[idx].button(scenario['name']):
            for key, val in scenario['values'].items():
                st.session_state[key] = val
else:
    st.sidebar.info("No hay escenarios predefinidos en el YAML.")

st.sidebar.divider()

# ==========================================
# BARRA LATERAL: DRIVERS (VARIABLES)
# ==========================================
st.sidebar.header("⚙️ Variables Operativas (Drivers)")
for driver in drivers_config:
    # Usar el ID como key para enlazar directamente con session_state
    st.sidebar.number_input(
        f"{driver['name']} ({driver.get('unit', '')})",
        key=driver['id'],
        step=0.5,
        format="%.1f"
    )

st.sidebar.divider()
st.sidebar.header("Financiamiento (Solo lectura)")
st.sidebar.text(f"Inversión Total: ${fin.get('total_investment', 0):,.0f}")
st.sidebar.text(f"Aporte Propio: ${fin.get('own_capital', 0):,.0f}")
st.sidebar.text(f"Tasa Anual: {fin.get('annual_rate_pct', 0)}%")
st.sidebar.text(f"Plazo (Meses): {fin.get('term_months', 0)}")

# ==========================================
# MOTOR DE CÁLCULO
# ==========================================
# 1. Preparar Diccionario de Variables para evaluar fórmulas
locales_eval = {driver['id']: st.session_state[driver['id']] for driver in drivers_config}

# 2. Cálculo de Cuota de Crédito
monto_credito = fin.get('total_investment', 0) - fin.get('own_capital', 0)
tasa_mensual = (fin.get('annual_rate_pct', 0) / 100) / 12
plazo_meses = fin.get('term_months', 0)
meses_gracia_credito = fin.get('grace_period_months', 0)

if monto_credito > 0 and tasa_mensual > 0:
    cuota_mensual = npf.pmt(tasa_mensual, plazo_meses, -monto_credito)
else:
    cuota_mensual = 0

# 3. Proyección Mes a Mes
meses_totales = meta.get('evaluation_years', 5) * 12
meses_adecuacion = meta.get('months_setup', 0)

flujos_mensuales = []
ingresos_operativos = []
opex_operativos = []

for m in range(meses_totales):
    es_adecuacion = m < meses_adecuacion
    
    total_ingresos_mes = 0
    total_opex_mes = 0
    detalle_mes = {"Mes": m + 1, "Etapa": "Adecuación" if es_adecuacion else "Operación"}
    
    for item in items:
        monto_item = 0
        
        # Lógica de aplicación
        aplica_en_adecuacion = item.get('apply_during_setup', True)
        meses_gracia_item = item.get('grace_period', 0)
        
        # Verificar si corresponde pagar/cobrar este mes
        if es_adecuacion and not aplica_en_adecuacion:
            monto_item = 0
        elif m < meses_gracia_item:
            monto_item = 0
        else:
            if item['behavior'] == 'fixed':
                monto_item = item['amount']
            elif item['behavior'] == 'variable':
                try:
                    cantidad = eval(item['quantity_formula'], {"__builtins__": None}, locales_eval)
                    monto_item = cantidad * item['unit_value']
                except Exception as e:
                    st.error(f"Error evaluando fórmula en {item['id']}: {e}")
                    monto_item = 0
        
        detalle_mes[item['name']] = monto_item
        
        if item['type'] == 'income':
            total_ingresos_mes += monto_item
        elif item['type'] == 'cost':
            total_opex_mes += monto_item

    ebitda = total_ingresos_mes - total_opex_mes
    
    # Lógica del crédito
    if meses_gracia_credito <= m < (plazo_meses + meses_gracia_credito):
        pago_cuota = cuota_mensual
    else:
        pago_cuota = 0
        
    flujo_neto = ebitda - pago_cuota
    
    detalle_mes["Ingresos Totales"] = total_ingresos_mes
    detalle_mes["OPEX Total"] = total_opex_mes
    detalle_mes["EBITDA"] = ebitda
    detalle_mes["Cuota Crédito"] = pago_cuota
    detalle_mes["Flujo Neto"] = flujo_neto
    
    flujos_mensuales.append(detalle_mes)
    
    if not es_adecuacion:
        ingresos_operativos.append(total_ingresos_mes)
        opex_operativos.append(total_opex_mes)

df_flujos = pd.DataFrame(flujos_mensuales)

# Agrupación anual para VAN y TIR
df_anual = df_flujos.groupby(df_flujos["Mes"] // 12).agg({
    'EBITDA': 'sum',
    'Flujo Neto': 'sum'
}).reset_index()

aporte_propio = fin.get('own_capital', 0)
inversion_total = fin.get('total_investment', 0)

flujo_caja_inversionista = [-aporte_propio if aporte_propio > 0 else 0] + df_anual['Flujo Neto'].tolist()
flujo_caja_proyecto = [-inversion_total] + df_anual['EBITDA'].tolist()

# ==========================================
# RESULTADOS EN PANTALLA
# ==========================================
st.subheader("📊 Resumen Promedio (Solo meses operativos)")
col1, col2, col3, col4 = st.columns(4)

promedio_ingresos = sum(ingresos_operativos)/len(ingresos_operativos) if ingresos_operativos else 0
promedio_opex = sum(opex_operativos)/len(opex_operativos) if opex_operativos else 0

col1.metric("Ingresos Mensuales", f"${promedio_ingresos:,.0f}")
col2.metric("Costos Op. (OPEX)", f"${promedio_opex:,.0f}")
col3.metric("Cuota Crédito Fija", f"${cuota_mensual:,.0f}")
col4.metric("EBITDA Promedio", f"${(promedio_ingresos - promedio_opex):,.0f}")

st.divider()

st.subheader("📈 Evaluación Financiera")
col_f1, col_f2 = st.columns(2)
tasa_dscto = meta.get('discount_rate_pct', 12.0)

van_proyecto = npf.npv((tasa_dscto/100), flujo_caja_proyecto)
try:
    tir_proyecto = npf.irr(flujo_caja_proyecto) * 100
except:
    tir_proyecto = 0

van_inversionista = npf.npv((tasa_dscto/100), flujo_caja_inversionista)
try:
    tir_inversionista = npf.irr(flujo_caja_inversionista) * 100
    tir_str = "Infinito (Sin aporte inicial)" if (tir_inversionista > 1000 or pd.isna(tir_inversionista)) else f"{tir_inversionista:.1f}%"
except:
    tir_str = "No calculable"

with col_f1:
    st.info(f"**Evaluación del Proyecto (Sin Deuda)**\n\n**VAN ({tasa_dscto}%):** ${van_proyecto:,.0f}\n\n**TIR Anual:** {tir_proyecto:.1f}%")

with col_f2:
    st.success(f"**Evaluación del Inversionista (Con Deuda)**\n\n**VAN ({tasa_dscto}%):** ${van_inversionista:,.0f}\n\n**TIR Anual:** {tir_str}")

st.subheader("Flujo de Caja Acumulado (Neto)")
df_flujos['Flujo Acumulado'] = df_flujos['Flujo Neto'].cumsum()
st.line_chart(df_flujos[['Flujo Acumulado']])

with st.expander("Ver Tabla Detallada Mes a Mes"):
    st.dataframe(df_flujos)

