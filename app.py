# =======================================================
# 📊 ANÁLISIS DE VENTAS DE GAS NATURAL VEHICULAR EN COLOMBIA
# =======================================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import streamlit as st
import geopandas as gpd
import folium
from streamlit_folium import st_folium
import branca.colormap as cm

# -------------------------------------------------------
# 🧩 CONFIGURACIÓN INICIAL
# -------------------------------------------------------
st.set_page_config(page_title="Análisis GNV Colombia", layout="wide")
sns.set_theme(style="whitegrid")

# -------------------------------------------------------
# 📁 LECTURA DE DATOS
# -------------------------------------------------------
dataset_EDA = pd.read_csv("Ventas_GNV_Muestra.csv")

# Limpieza de columnas numéricas
columnas_a_convertir = ["VEHICULOS_ATENDIDOS", "CANTIDAD_VOLUMEN_SUMINISTRADO", "NUMERO_DE_VENTAS"]
for col in columnas_a_convertir:
    dataset_EDA[col] = pd.to_numeric(dataset_EDA[col].astype(str).str.replace(",", "", regex=True), errors="coerce")

dataset_EDA = dataset_EDA.drop(columns=["LATITUD", "LONGITUD"], errors="ignore")

# -------------------------------------------------------
# 📚 NAVEGACIÓN LATERAL
# -------------------------------------------------------
st.sidebar.title("📍 Navegación")
section = st.sidebar.radio(
    "Selecciona una sección:",
    [
        "Contexto",
        "Análisis Exploratorio",
        "Visualizaciones",
        "Mapa Interactivo",
        "Conclusiones"
    ]
)

# =======================================================
# 🧭 SECCIÓN 1: CONTEXTO
# =======================================================
if section == "Contexto":
    st.title("⛽ Contexto del Análisis")
    st.image("LOGO_GNV.png", use_container_width=True)
    st.markdown("""
    El Gas Natural Vehicular (GNV) se ha consolidado como una alternativa energética clave en Colombia, 
    tanto por su menor impacto ambiental como por su competitividad económica frente a los combustibles líquidos.
    
    El análisis de datos en este sector permite:
    - 📈 Identificar patrones de consumo y demanda regional.
    - 🏭 Evaluar el desempeño de estaciones de servicio.
    - 💰 Optimizar la planeación y distribución de recursos energéticos.
    
    En este proyecto exploraremos cómo ha evolucionado la **demanda y distribución del GNV** entre 2021 y 2025.
    """)

# =======================================================
# 📊 SECCIÓN 2: ANÁLISIS EXPLORATORIO
# =======================================================
elif section == "Análisis Exploratorio":
    st.title("📊 Análisis Exploratorio de Datos (EDA)")
    st.write("Vista previa de los datos:")
    st.dataframe(dataset_EDA.head())

    st.markdown("### Estadísticas descriptivas")
    st.dataframe(dataset_EDA.describe().T)

# =======================================================
# 📈 SECCIÓN 3: VISUALIZACIONES
# =======================================================
elif section == "Visualizaciones":
    st.title("📈 Visualizaciones de las Ventas y Consumo de GNV")

    # --- 1) Comparativa anual
    v_num = ["VEHICULOS_ATENDIDOS", "CANTIDAD_VOLUMEN_SUMINISTRADO", "NUMERO_DE_VENTAS"]
    variable = st.selectbox("Selecciona una variable para visualizar:", v_num)

    fig, ax = plt.subplots(figsize=(7,4))
    sns.barplot(x="ANIO_VENTA", y=variable, data=dataset_EDA, palette="viridis", errorbar=None)
    ax.set_title(f"{variable} por Año")
    st.pyplot(fig)

    # --- 2) EDS Activas por Departamento
    Año = st.selectbox("Selecciona el año:", sorted(dataset_EDA["ANIO_VENTA"].unique()))
    df_filtrado = dataset_EDA.query("ANIO_VENTA == @Año and DEPARTAMENTO != 'BOGOTA D.C.'")
    orden_deptos = sorted(df_filtrado["DEPARTAMENTO"].unique())

    fig, ax = plt.subplots(figsize=(7,4))
    sns.barplot(x="DEPARTAMENTO", y="EDS_ACTIVAS", data=df_filtrado, palette="viridis", order=orden_deptos, errorbar=None)
    ax.set_title(f"EDS Activas en {Año}")
    plt.xticks(rotation=70)
    st.pyplot(fig)

    # --- 3) Línea temporal por departamento
    st.markdown("### Evolución mensual del suministro de GNV (2021-2025)")
    df = dataset_EDA.copy()
    df["FECHA"] = pd.to_datetime(dict(year=df["ANIO_VENTA"], month=df["MES_VENTA"], day=1))
    mensual = df.groupby(["DEPARTAMENTO", "FECHA"])["CANTIDAD_VOLUMEN_SUMINISTRADO"].sum().reset_index()
    pivot = mensual.pivot(index="FECHA", columns="DEPARTAMENTO", values="CANTIDAD_VOLUMEN_SUMINISTRADO")
    top_deptos = pivot.sum().nlargest(6).index.tolist()
    deptos_sel = st.multiselect("Selecciona departamentos:", pivot.columns.tolist(), default=top_deptos)

    if deptos_sel:
        fig, ax = plt.subplots(figsize=(12,6))
        pivot[deptos_sel].plot(ax=ax)
        ax.set_title("Evolución mensual de la demanda de GNV")
        ax.set_xlabel("Fecha")
        ax.set_ylabel("Volumen (m³)")
        ax.legend(title="Departamento", bbox_to_anchor=(1.02, 1))
        st.pyplot(fig)

# =======================================================
# 🗺️ SECCIÓN 4: MAPA INTERACTIVO
# =======================================================
elif section == "Mapa Interactivo":
    st.title("🗺️ Evolución espacial del suministro de GNV en Colombia")

    dataset_geografico = gpd.read_file("colombia_municipios_simplificado.geojson")
    shapefile_util = dataset_geografico[["mpio_cdpmp", "mpio_cnmbr", "dpto_cnmbr", "geometry"]].copy()
    shapefile_util["mpio_cdpmp"] = shapefile_util["mpio_cdpmp"].astype(int)
    dataset_EDA["CODIGO_MUNICIPIO_DANE"] = dataset_EDA["CODIGO_MUNICIPIO_DANE"].astype(int)

    df_merged = dataset_EDA.merge(shapefile_util, left_on="CODIGO_MUNICIPIO_DANE", right_on="mpio_cdpmp", how="left")
    gdf = gpd.GeoDataFrame(df_merged, geometry="geometry")

    anios_disponibles = sorted(gdf["ANIO_VENTA"].dropna().unique().tolist())
    anio_sel = st.slider("Selecciona el año:", int(min(anios_disponibles)), int(max(anios_disponibles)))

    df_anio = gdf[gdf["ANIO_VENTA"] == anio_sel].copy()
    df_anio = df_anio[df_anio.geometry.notnull() & df_anio.geometry.is_valid]
    df_anio["geometry"] = df_anio["geometry"].simplify(tolerance=0.01, preserve_topology=True)

    # Escala de colores reducida (en miles)
    df_anio["VOL_K"] = df_anio["CANTIDAD_VOLUMEN_SUMINISTRADO"] / 1000
    colormap = cm.linear.YlOrRd_09.scale(df_anio["VOL_K"].min(), df_anio["VOL_K"].max())
    colormap.caption = "Volumen suministrado (miles de m³)"

    m = folium.Map(location=[4.6, -74.1], zoom_start=6, tiles="cartodb positron")

    folium.GeoJson(
        df_anio,
        style_function=lambda feature: {
            "fillColor": colormap(feature["properties"]["VOL_K"]),
            "color": "black",
            "weight": 0.3,
            "fillOpacity": 0.8
        },
        tooltip=folium.features.GeoJsonTooltip(
            fields=["mpio_cnmbr", "dpto_cnmbr", "VOL_K"],
            aliases=["Municipio", "Departamento", "Volumen (m³)"]
        )
    ).add_to(m)
    colormap.add_to(m)
    st_folium(m, width=900, height=600)

    st.info("""
    ⚠️ **Nota:** No se dispone de información completa para todos los municipios del país.  
    El mapa refleja únicamente los registros disponibles en el dataset oficial del  
    **Ministerio de Minas y Energía (Datos Abiertos de Colombia)**.
    """)

# =======================================================
# 🧩 SECCIÓN 5: CONCLUSIONES
# =======================================================
elif section == "Conclusiones":
    st.title("🧩 Conclusiones y puntos de mejora")

    st.markdown("""
    - 💡 El consumo de GNV muestra una **tendencia de crecimiento estable**, concentrada en departamentos como Antioquia, Valle y Cundinamarca.  
    - ⚙️ El número de **EDS activas** también presenta correlación positiva con el volumen suministrado.  
    - 🗺️ A nivel geográfico, la cobertura no es completa; se observan **zonas sin información** principalmente en regiones rurales o de baja densidad vehicular.
    - 📊 Futuras versiones podrían integrar precios promedio, análisis de estacionalidad y modelos predictivos basados en series temporales.
    """)

    st.success("Proyecto completado exitosamente 🎯")

