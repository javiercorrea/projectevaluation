import streamlit as st
import pandas as pd
import numpy_financial as npf

st.set_page_config(page_title="Simulador Parque Indoor Chile", layout="wide")

st.title("🎢 Simulador de Negocio: Centro de Entretenimiento Infantil (CL)")
st.markdown("Modelo ajustado con flujo de caja financiero real (CAPEX, Deuda y Capital de Trabajo). Pasa el cursor sobre el ícono **(?)** en cada campo para más detalles.")

# ==========================================
# GESTIÓN DE ESTADO (SESSION STATE)
# ==========================================
if 'ninos_semana' not in st.session_state:
    st.session_state['ninos_semana'] = 7.0
if 'ninos_finde' not in st.session_state:
    st.session_state['ninos_finde'] = 2.0

# ==========================================
# BARRA LATERAL: BOTONES DE ESCENARIO
# ==========================================
st.sidebar.header("🚀 Cargar Escenario Rápido")
col_pes, col_base, col_opt = st.sidebar.columns(3)

if col_pes.button("Pesimista"):
    st.session_state['ninos_semana'] = 5.0
    st.session_state['ninos_finde'] = 1.0

if col_base.button("Base"):
    st.session_state['ninos_semana'] = 7.0
    st.session_state['ninos_finde'] = 2.0

if col_opt.button("Optimista"):
    st.session_state['ninos_semana'] = 10.0
    st.session_state['ninos_finde'] = 4.0

st.sidebar.divider()

# ==========================================
# BARRA LATERAL: 1. INVERSIÓN Y CAPEX
# ==========================================
st.sidebar.header("1. Inversión Inicial (CAPEX)")
inversion_equipos = st.sidebar.number_input("Equipos, Flete e Instalación $", value=80000000, step=1000000, help="Costo total de comprar en origen, importar a puerto chileno, transporte terrestre y armar los juegos en el local.")
gastos_legales = st.sidebar.number_input("Permisos (TE1, Arq, Patente) $", value=1500000, step=100000, help="Pagos por certificaciones eléctricas, arquitectos para cambio de destino comercial y trámites municipales.")

st.sidebar.subheader("Costos de Entrada Inmobiliaria")
arriendo_base = st.sidebar.number_input("Valor Arriendo Mensual Base $", value=3000000, step=100000, help="Canon de arriendo (ej. galpón o local comercial en La Florida u otro polo urbano).")
meses_garantia = st.sidebar.number_input("Meses de Garantía Requeridos", value=1, min_value=0, max_value=6, help="Meses adelantados que exige el arrendador en custodia por posibles daños.")
paga_corredor = st.sidebar.checkbox("¿Se paga comisión a corredor? (50% + IVA)", value=True, help="Estándar inmobiliario. Se suma al desembolso inicial de caja.")

comision_corredor = (arriendo_base * 0.5 * 1.19) if paga_corredor else 0
monto_garantia = arriendo_base * meses_garantia

inversion_total = inversion_equipos + gastos_legales + comision_corredor + monto_garantia

st.sidebar.subheader("Financiamiento y Capital de Trabajo")
aporte_propio = st.sidebar.number_input("Aporte Propio Inicial (Capital tuyo) $", value=0, step=1000000, help="Dinero que pones de tu bolsillo. Disminuye el monto que le pedirás al banco.")
capital_trabajo_banco = st.sidebar.number_input("Capital de Trabajo pedido al Banco $", value=15000000, step=1000000, help="Dinero líquido extra que solicitas en el crédito para cubrir gastos fijos de los primeros meses (Valle de la Muerte).")

monto_credito = (inversion_total + capital_trabajo_banco) - aporte_propio

st.sidebar.info(f"**CAPEX Duro:** ${inversion_total:,.0f}\n\n**Capital de Trabajo:** ${capital_trabajo_banco:,.0f}\n\n**Total Crédito a Pedir:** ${monto_credito:,.0f}")

# ==========================================
# BARRA LATERAL: 2. FINANCIAMIENTO Y CALENDARIO
# ==========================================
st.sidebar.header("2. Tiempos y Financiamiento")
meses_nombres_completos = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
mes_inicio_nombre = st.sidebar.selectbox("Mes de Inicio del Proyecto", meses_nombres_completos, help="Mes en que recibes las llaves y comienzas a pagar los compromisos.")
mes_inicio_idx = meses_nombres_completos.index(mes_inicio_nombre)

meses_adecuacion = st.sidebar.number_input("Meses Adecuación (Sin ingresos)", value=2, min_value=0, max_value=12, help="Tiempo instalando. Gastas plata pero no entran clientes ni pagas sueldos operativos.")
meses_gracia_arriendo = st.sidebar.number_input("Meses Gracia Arriendo (No se paga)", value=1, min_value=0, max_value=12, help="Meses libres de pago negociados con el dueño del local comercial.")

tasa_anual_credito = st.sidebar.number_input("Tasa Crédito Anual (%)", value=13.8, help="Tasa de interés comercial para Pymes en Chile. Altera la cuota mensual.")
plazo_meses = st.sidebar.number_input("Plazo Crédito (Meses)", value=60, step=12, help="Duración del préstamo bancario.")
meses_gracia_credito = st.sidebar.number_input("Meses Gracia Crédito (Se pospone pago)", value=2, min_value=0, max_value=12, help="Tiempo que el banco te permite no pagar la cuota mientras instalas el negocio.")

# ==========================================
# BARRA LATERAL: 3. INGRESOS BASE
# ==========================================
st.sidebar.header("3. Precios y Asistencia Base")
ticket_semana = st.sidebar.number_input("Precio Ticket Semana $", value=7000, step=500, help="Valor promedio cobrado por niño de martes a viernes.")
ticket_finde = st.sidebar.number_input("Precio Ticket Fin de Semana $", value=8500, step=500, help="Valor cobrado los fines de semana (promedio entre mañana/tarde).")
gasto_extra = st.sidebar.number_input("Gasto Extra Promedio (Snacks) $", value=1500, step=100, help="Venta de comida, bedidas o calcetines que se genera por cada entrada.")

ninos_dia_semana = st.sidebar.number_input("Niños/Día (Mar-Vie)", key='ninos_semana', step=0.5, format="%.1f", help="Niños promedio en total por día hábil.")
ninos_10min_finde = st.sidebar.number_input("Niños cada 10 min (Sab-Dom)", key='ninos_finde', step=0.5, format="%.1f", help="Tasa de flujo de ingreso sábados y domingos (afecta exponencialmente).")

# ==========================================
# BARRA LATERAL: 4. COSTOS OPERATIVOS (OPEX)
# ==========================================
st.sidebar.header("4. OPEX Fijo Mensual")
sueldos = st.sidebar.number_input("Sueldos y Mutualidad (Admin+Monitores) $", value=2500000, step=100000, help="Nómina bruta mensual más el seguro laboral de accidentes obligatorio (ACHS/Mutual).")
servicios = st.sidebar.number_input("Servicios y Gastos Comunes $", value=600000, step=50000, help="Luz, agua, internet, y cuota de mantenimiento si es un recinto cerrado.")
seguros = st.sidebar.number_input("Seguros (Resp. Civil) $", value=150000, step=10000, help="Póliza para cubrir daños por posibles accidentes de los clientes.")
marketing = st.sidebar.number_input("Marketing y Publicidad $", value=300000, step=50000, help="Presupuesto para Instagram Ads o material físico promocional.")
mantencion = st.sidebar.number_input("Mantención, Aseo y Sanitización $", value=300000, step=50000, help="Costo de insumos de limpieza y arreglos menores recurrentes (ej. mallas).")
contabilidad_rrhh = st.sidebar.number_input("Contabilidad y Software RRHH $", value=200000, step=25000, help="Honorarios de contadores y licencias para emitir liquidaciones.")
patente_scd = st.sidebar.number_input("Prorrateo Patente y Derechos SCD $", value=80000, step=10000, help="Proporción mensual del pago semestral municipal y derechos musicales por el uso de parlantes.")

st.sidebar.header("5. OPEX Variable")
costo_variable_nino = st.sidebar.number_input("Costo Insumos por Niño $", value=300, step=50, help="Costo directo por niño atendido (insumos de snacks, papel higiénico).")
comision_transbank = st.sidebar.number_input("Comisión Medios de Pago (% s/ ventas)", value=2.0, step=0.1, help="Descuento que realiza Transbank u otro procesador al pagar con tarjeta.")

st.sidebar.header("6. Evaluación")
anios_evaluacion = st.sidebar.number_input("Años a proyectar", value=5, min_value=1, max_value=10, help="Horizonte de tiempo en que se evalúa la supervivencia de la empresa.")
tasa_descuento = st.sidebar.number_input("Tasa de Descuento Anual (%)", value=12.0, help="Costo de oportunidad para descontar los flujos (el rendimiento de una inversión segura como referencia).")

# ==========================================
# CÁLCULO DE CUOTA DE CRÉDITO
# ==========================================
tasa_mensual = (tasa_anual_credito / 100) / 12
if monto_credito > 0 and tasa_mensual > 0:
    cuota_mensual = npf.pmt(tasa_mensual, plazo_meses, -monto_credito)
else:
    cuota_mensual = 0

# ==========================================
# PARÁMETROS AVANZADOS: ESTACIONALIDAD
# ==========================================
with st.expander("⚙️ Multiplicadores de Estacionalidad Anual (Mes 4 Op. en adelante)"):
    st.markdown("Los meses varían según la demanda escolar y época del año. 1.0 es la demanda base normal.")
    cols = st.columns(6)
    meses_nombres = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
    multiplicadores = []

    # Valores ajustados a la realidad de vacaciones escolares e invierno solicitados
    default_vals = [0.8, 0.5, 1.0, 1.0, 1.0, 1.2, 2.0, 1.2, 1.0, 1.0, 1.0, 1.2]

    for i, mes in enumerate(meses_nombres):
        with cols[i % 6]:
            val = st.number_input(mes, value=default_vals[i], step=0.1, format="%.1f")
            multiplicadores.append(val)

# ==========================================
# CURVA DE MARCHA BLANCA (PRIMEROS 3 MESES)
# ==========================================
st.subheader("🚀 Curva de Apertura (Primeros 3 Meses Operativos)")
st.markdown("La demanda se estabiliza de a poco. Puedes modificar qué porcentaje de tu 'Público Base' logras atraer en el arranque.")
datos_inicio = [
    {"Mes Operativo": 1, "Niños/Día (Semana)": round(ninos_dia_semana * 0.5, 1), "Niños/10min (Finde)": round(ninos_10min_finde * 0.5, 1)},
    {"Mes Operativo": 2, "Niños/Día (Semana)": round(ninos_dia_semana * 0.75, 1), "Niños/10min (Finde)": round(ninos_10min_finde * 0.75, 1)},
    {"Mes Operativo": 3, "Niños/Día (Semana)": round(ninos_dia_semana * 0.9, 1), "Niños/10min (Finde)": round(ninos_10min_finde * 0.9, 1)}
]
df_inicio_base = pd.DataFrame(datos_inicio)
# Removida el deprecado use_container_width
df_primeros_meses = st.data_editor(df_inicio_base, disabled=["Mes Operativo"], hide_index=True)

# ==========================================
# CÁLCULO DEL FLUJO DE CAJA Y MOVIMIENTOS
# ==========================================
meses_totales = anios_evaluacion * 12
dias_semana_mes = 16
dias_finde_mes = 8

flujos_mensuales = []
ingresos_operativos_lista = []
opex_operativos_lista = []
caja_acumulada_empresa = 0

for m in range(meses_totales):
    idx_mes_calendario = (mes_inicio_idx + m) % 12
    nombre_mes = meses_nombres[idx_mes_calendario]
    es_adecuacion = (m < meses_adecuacion)

    # 1. MOVIMIENTOS DE CAPITAL
    if m == 0:
        capex_out = -inversion_total
        ingreso_banco_in = monto_credito
        aporte_dueño_in = aporte_propio
    else:
        capex_out = 0
        ingreso_banco_in = 0
        aporte_dueño_in = 0

    # 2. DEMANDA Y VENTAS
    if es_adecuacion:
        ninos_semana = 0
        ninos_finde = 0
    else:
        mes_operativo = m - meses_adecuacion + 1
        if mes_operativo <= 3:
            fila_inicio = df_primeros_meses.iloc[mes_operativo - 1]
            ninos_semana = float(fila_inicio["Niños/Día (Semana)"]) * dias_semana_mes
            ninos_finde = float(fila_inicio["Niños/10min (Finde)"]) * 6 * 10 * dias_finde_mes
        else:
            mult = multiplicadores[idx_mes_calendario]
            ninos_semana = ninos_dia_semana * mult * dias_semana_mes
            ninos_finde = ninos_10min_finde * mult * 6 * 10 * dias_finde_mes

    total_ninos = ninos_semana + ninos_finde
    ingresos_totales = (ninos_semana * ticket_semana) + (ninos_finde * ticket_finde) + (total_ninos * gasto_extra)

    # 3. COSTOS OPERATIVOS (OPEX)
    arriendo_mes = 0 if (m < meses_gracia_arriendo) else arriendo_base
    sueldos_mes = 0 if es_adecuacion else sueldos
    mantencion_mes = 0 if es_adecuacion else mantencion

    costos_fijos_mes = arriendo_mes + sueldos_mes + servicios + seguros + marketing + mantencion_mes + contabilidad_rrhh + patente_scd
    costo_variable_insumos = total_ninos * costo_variable_nino
    costo_medios_pago = ingresos_totales * (comision_transbank / 100)

    opex_total = costos_fijos_mes + costo_variable_insumos + costo_medios_pago
    ebitda = ingresos_totales - opex_total

    # 4. PAGO DE DEUDA
    pago_cuota = cuota_mensual if (meses_gracia_credito <= m < (plazo_meses + meses_gracia_credito)) else 0

    # 5. FLUJOS DE CAJA
    flujo_mes_empresa = ebitda + capex_out + ingreso_banco_in + aporte_dueño_in - pago_cuota
    caja_acumulada_empresa += flujo_mes_empresa

    flujo_puro_proyecto = ebitda + capex_out
    flujo_puro_inversionista = ebitda + capex_out + ingreso_banco_in - pago_cuota

    if not es_adecuacion:
        ingresos_operativos_lista.append(ingresos_totales)
        opex_operativos_lista.append(opex_total)

    flujos_mensuales.append({
        "N° Mes Proy.": m + 1,
        "Mes Calendario": nombre_mes,
        "Etapa": "Adecuación" if es_adecuacion else f"Mes Op. {mes_operativo}",
        "EBITDA (Ventas - Costos)": ebitda,
        "CAPEX (Inversión)": capex_out,
        "Ingreso Crédito Banco": ingreso_banco_in,
        "Pago Cuota Crédito": -pago_cuota,
        "Aporte Inicial Dueños": aporte_dueño_in,
        "Flujo Caja del Mes": flujo_mes_empresa,
        "Caja Acumulada Empresa": caja_acumulada_empresa,
        "_Flujo_Inversionista_VAN": flujo_puro_inversionista,
        "_Flujo_Proyecto_VAN": flujo_puro_proyecto
    })

df_flujos = pd.DataFrame(flujos_mensuales)

# ==========================================
# CÁLCULO DE CAPITAL DE TRABAJO REQUERIDO
# ==========================================
df_sin_aporte = df_flujos.copy()
df_sin_aporte['Caja sin Aporte'] = (df_sin_aporte['Flujo Caja del Mes'] - df_sin_aporte['Aporte Inicial Dueños']).cumsum()
peor_momento_caja = df_sin_aporte['Caja sin Aporte'].min()
capital_trabajo_extra_requerido = abs(peor_momento_caja) if peor_momento_caja < 0 else 0

total_bolsillo_dueños = aporte_propio + capital_trabajo_extra_requerido

# ==========================================
# MÉTRICAS Y RESULTADOS EN PANTALLA
# ==========================================
st.divider()
st.subheader("💰 Requerimiento Real de Capital (Salida del Bolsillo)")
st.markdown("Esto es lo que **realmente debe salir de los inversionistas** considerando la inversión inicial y los meses en rojo antes del Break Even.")

col_bolsillo1, col_bolsillo2, col_bolsillo3 = st.columns(3)
col_bolsillo1.metric("Aporte Propio Definido (Mes 1)", f"${aporte_propio:,.0f}")
col_bolsillo2.metric("Capital de Trabajo Extra Requerido", f"${capital_trabajo_extra_requerido:,.0f}", help="Es el déficit máximo acumulado del flujo de caja. Si el banco no te prestó suficiente, deberás poner esta diferencia para no quebrar.")
col_bolsillo3.metric("Bolsillo Total Necesario de Dueños", f"${total_bolsillo_dueños:,.0f}")

st.divider()

st.subheader("📊 Resumen Operativo Promedio (Solo meses abiertos)")
col1, col2, col3 = st.columns(3)
prom_ingresos = sum(ingresos_operativos_lista)/len(ingresos_operativos_lista) if ingresos_operativos_lista else 0
prom_opex = sum(opex_operativos_lista)/len(opex_operativos_lista) if opex_operativos_lista else 0
col1.metric("Ingresos Mensuales Promedio", f"${prom_ingresos:,.0f}")
col2.metric("Costos Op. (OPEX) Promedio", f"${prom_opex:,.0f}")
col3.metric("Cuota Crédito Fija", f"${cuota_mensual:,.0f}")

st.divider()
st.subheader("📈 Evaluación Financiera (A proyectar)")
col_f1, col_f2 = st.columns(2)

flujo_inversionista = df_flujos['_Flujo_Inversionista_VAN'].tolist()
flujo_inversionista[0] = flujo_inversionista[0] - aporte_propio
van_inversionista = npf.npv((tasa_descuento/100), flujo_inversionista)
try:
    tir_inversionista = npf.irr(flujo_inversionista) * 100
    tir_str = f"{tir_inversionista:.1f}%" if not pd.isna(tir_inversionista) and tir_inversionista < 1000 else "Infinito"
except:
    tir_str = "No calculable"

flujo_proyecto = df_flujos['_Flujo_Proyecto_VAN'].tolist()
van_proyecto = npf.npv((tasa_descuento/100), flujo_proyecto)
try:
    tir_proyecto = npf.irr(flujo_proyecto) * 100
except:
    tir_proyecto = 0

with col_f1:
    st.info(f"**Evaluación del Proyecto (Sin Deuda)**\n\n**VAN ({tasa_descuento}%):** ${van_proyecto:,.0f}\n\n**TIR Anual:** {tir_proyecto:.1f}%")

with col_f2:
    st.success(f"**Evaluación del Inversionista (Con Deuda)**\n\n**VAN ({tasa_descuento}%):** ${van_inversionista:,.0f}\n\n**TIR Anual:** {tir_str}")

st.subheader("Caja Acumulada de la Empresa")
st.line_chart(df_flujos[['Caja Acumulada Empresa']])

with st.expander("Ver Tabla de Flujo Financiero Detallada (Mensual)"):
    df_mostrar = df_flujos.drop(columns=['_Flujo_Inversionista_VAN', '_Flujo_Proyecto_VAN'])
    # Removido el use_container_width
    st.dataframe(df_mostrar.style.format({
        "EBITDA (Ventas - Costos)": "${:,.0f}",
        "CAPEX (Inversión)": "${:,.0f}",
        "Ingreso Crédito Banco": "${:,.0f}",
        "Pago Cuota Crédito": "${:,.0f}",
        "Aporte Inicial Dueños": "${:,.0f}",
        "Flujo Caja del Mes": "${:,.0f}",
        "Caja Acumulada Empresa": "${:,.0f}"
    }))

