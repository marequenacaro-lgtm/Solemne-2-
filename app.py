import streamlit as st
import requests
import pandas as pd
import matplotlib.pyplot as plt

# Configuración de la página
st.set_page_config(
    page_title="Establecimientos de Salud en Chile",
    page_icon="🏥",
    layout="wide"
)

st.title("Establecimientos de Salud en Chile")
st.caption("Análisis interactivo de datos abiertos del Gobierno de Chile")

# Obtener y procesar los datos
@st.cache_data(ttl=3600)
def cargar_datos():

    url = "https://datos.gob.cl/api/3/action/datastore_search"

    parametros = {
        "resource_id": "2c44d782-3365-44e3-aefb-2c8b8363a1bc",
        "limit": 10000
    }

    respuesta = requests.get(url, params=parametros, timeout=60)
    respuesta.raise_for_status()
    datos = respuesta.json()

    if not datos["success"]:
        raise ValueError("La API no entregó los datos correctamente")

    df = pd.DataFrame(datos["result"]["records"])

    df = df[[
        "EstablecimientoCodigo",
        "EstablecimientoGlosa",
        "RegionGlosa",
        "ComunaGlosa",
        "TipoEstablecimientoGlosa",
        "TipoSistemaSaludGlosa",
        "TieneServicioUrgencia",
        "EstadoFuncionamiento",
        "NivelComplejidadEstabGlosa"
    ]].copy()

    df.columns = [
        "Codigo", "Establecimiento", "Region",
        "Comuna", "Tipo", "Sistema",
        "Urgencia", "Estado", "Complejidad"
    ]

    df = df.fillna("Sin información")
    df["Estado"] = df["Estado"].str.capitalize()

    return df

# Control de errores
try:
    df = cargar_datos()
except Exception as error:
    st.error(f"Error al obtener los datos: {error}")
    st.stop()

# Seleccionar establecimientos vigentes
df_activos = df[df["Estado"] == "Vigente en operación habitual"]

# Menú lateral de filtros
st.sidebar.header("Filtros de búsqueda")

region = st.sidebar.selectbox(
    "Seleccionar región",
    ["Todas"] + sorted(df_activos["Region"].unique())
)

sistema = st.sidebar.selectbox(
    "Seleccionar sistema de salud",
    ["Todos"] + sorted(df_activos["Sistema"].unique())
)

# Aplicar filtros
df_filtrado = df_activos.copy()

if region != "Todas":
    df_filtrado = df_filtrado[df_filtrado["Region"] == region]

if sistema != "Todos":
    df_filtrado = df_filtrado[df_filtrado["Sistema"] == sistema]

if df_filtrado.empty:
    st.warning("No existen registros para los filtros seleccionados")
    st.stop()

# Indicadores principales
col1, col2, col3 = st.columns(3)

col1.metric("Establecimientos vigentes", len(df_filtrado))
col2.metric("Sistema público",
            len(df_filtrado[df_filtrado["Sistema"] == "Público"]))
col3.metric("Sistema privado",
            len(df_filtrado[df_filtrado["Sistema"] == "Privado"]))

# Gráfico de distribución territorial
st.subheader("Distribución territorial")

campo = "Region" if region == "Todas" else "Comuna"
por_ubicacion = df_filtrado[campo].value_counts()

fig1, ax1 = plt.subplots(figsize=(10, 6))

por_ubicacion.sort_values().plot(
    kind="barh", color="teal", ax=ax1
)

ax1.set_xlabel("Cantidad de establecimientos")
ax1.set_ylabel(campo)
fig1.tight_layout()

st.pyplot(fig1)
plt.close(fig1)

# Gráfico por sistema de salud
st.subheader("Distribución por sistema de salud")

sistemas = df_filtrado["Sistema"].where(
    df_filtrado["Sistema"].isin(["Público", "Privado"]),
    "Otros y sin información"
)

por_sistema = sistemas.value_counts()

fig2, ax2 = plt.subplots(figsize=(6, 5))

ax2.pie(
    por_sistema,
    labels=por_sistema.index,
    autopct="%1.1f%%",
    startangle=90
)

st.pyplot(fig2)
plt.close(fig2)

# Gráfico por tipo de establecimiento
st.subheader("Tipos de establecimientos más frecuentes")

por_tipo = df_filtrado["Tipo"].value_counts().head(10)

fig3, ax3 = plt.subplots(figsize=(10, 6))

por_tipo.sort_values().plot(
    kind="barh", color="steelblue", ax=ax3
)

ax3.set_xlabel("Cantidad de establecimientos")
fig3.tight_layout()

st.pyplot(fig3)
plt.close(fig3)

# Tabla de resultados
st.subheader("Detalle de establecimientos")
st.dataframe(df_filtrado)

st.caption("Fuente: datos.gob.cl | Solemne II - María Requena")
