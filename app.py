"""
App Streamlit - Construcción del Flujo de Caja de Proyectos
Evaluación Privada de Proyectos
"""

import streamlit as st
import pandas as pd
from calculos import (
    calcular_depreciacion, calcular_capital_trabajo,
    calcular_ir_fce, calcular_escudo_tributario,
    calcular_ffn, calcular_pyg, calcular_van, calcular_tir
)

# ─────────────────────────────────────────────
st.set_page_config(page_title="Flujo de Caja", layout="wide")
st.title("📊 Constructor de Flujo de Caja")
st.caption("Evaluación Privada de Proyectos — Motor automático")

# ─────────────────────────────────────────────
# SIDEBAR: CONFIGURACIÓN GENERAL
# ─────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Configuración del proyecto")

    nombre_proyecto = st.text_input("Nombre del proyecto", "Mi Proyecto")
    periodos = st.number_input("Vida útil (años)", min_value=1, max_value=20, value=4)
    tasa_ir = st.number_input("Impuesto a la renta (%)", value=30.0) / 100
    tasa_descuento = st.number_input("Tasa de descuento / COK (%)", value=10.0) / 100

    st.divider()
    st.subheader("Opciones del modelo")
    hay_igv = st.toggle("¿Hay IGV?", value=False)
    hay_financiamiento = st.toggle("¿Hay financiamiento / deuda?", value=False)
    hay_inflacion = st.toggle("¿Hay inflación?", value=False)
    hay_credito_ventas = st.toggle("¿Ventas al crédito (CC)?", value=False)
    permite_perdidas = st.toggle("¿Se acumulan pérdidas tributarias?", value=True)

    if hay_igv:
        tasa_igv = st.number_input("Tasa IGV (%)", value=19.0) / 100
    else:
        tasa_igv = 0.0

    if hay_inflacion:
        inflacion = st.number_input("Inflación anual (%)", value=40.0) / 100
    else:
        inflacion = 0.0

n = int(periodos)
etiquetas_periodos = [str(i) for i in range(1, n + 1)]

# ─────────────────────────────────────────────
# TABS PRINCIPALES
# ─────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "💰 Ingresos",
    "🏗️ Inversión & Costos",
    "🏦 Financiamiento",
    "📈 Resultados",
    "📋 PyG"
])

# ══════════════════════════════════════════════
# TAB 1: INGRESOS
# ══════════════════════════════════════════════
with tab1:
    st.subheader("Módulo de Ingresos")

    num_productos = st.number_input("Nº de productos/servicios", min_value=1, max_value=10, value=1)

    productos_data = []
    ingresos_sin_igv = [0.0] * n
    ingresos_con_igv = [0.0] * n

    for i in range(int(num_productos)):
        with st.expander(f"Producto {i+1}", expanded=True):
            col1, col2 = st.columns(2)
            with col1:
                nombre_prod = st.text_input(f"Nombre", key=f"prod_nombre_{i}", value=f"Producto {i+1}")
                precio = st.number_input(f"Precio unitario (sin IGV)", key=f"prod_precio_{i}", value=0.0)
            with col2:
                tiene_igv_prod = st.checkbox(f"¿Grava IGV?", key=f"prod_igv_{i}", value=hay_igv)

            st.markdown("**Cantidades por período:**")
            cols = st.columns(n)
            cantidades = []
            for t in range(n):
                with cols[t]:
                    q = st.number_input(f"Per. {t+1}", key=f"prod_cant_{i}_{t}", value=0.0, min_value=0.0)
                    cantidades.append(q)

            # Calcular ingresos con inflación
            for t in range(n):
                factor_inf = (1 + inflacion) ** (t + 1) if inflacion > 0 else 1.0
                ingreso_t = precio * factor_inf * cantidades[t]
                ingresos_sin_igv[t] += ingreso_t
                if tiene_igv_prod and hay_igv:
                    ingresos_con_igv[t] += ingreso_t * (1 + tasa_igv)
                else:
                    ingresos_con_igv[t] += ingreso_t

    # Ventas al crédito
    if hay_credito_ventas:
        st.subheader("Cuentas por cobrar (CC)")
        st.caption("Ingresa las CC al final de cada período. Se cobran en el período siguiente.")
        cols = st.columns(n)
        cc = []
        for t in range(n):
            with cols[t]:
                cc_t = st.number_input(f"CC Per. {t+1}", key=f"cc_{t}", value=0.0, min_value=0.0)
                cc.append(cc_t)

        # Recalcular ingresos efectivos (caja)
        ingresos_caja = []
        ventas_totales_credito = [ingresos_sin_igv[t] + cc[t] for t in range(n)]
        for t in range(n):
            cc_anterior = cc[t-1] if t > 0 else 0.0
            ingresos_caja.append(ingresos_sin_igv[t] + cc_anterior)
        ingresos_sin_igv_efectivos = ingresos_caja
        # Para PyG se usan ventas totales
        ingresos_pyg = ventas_totales_credito
    else:
        ingresos_sin_igv_efectivos = ingresos_sin_igv
        ingresos_pyg = ingresos_sin_igv

    # Preview ingresos
    df_ing = pd.DataFrame({
        "Período": etiquetas_periodos,
        "Ingresos (sin IGV)": [f"{x:,.2f}" for x in ingresos_sin_igv_efectivos],
        "Ingresos (con IGV)": [f"{x:,.2f}" for x in ingresos_con_igv],
    })
    st.dataframe(df_ing, use_container_width=True)

# ══════════════════════════════════════════════
# TAB 2: INVERSIÓN & COSTOS
# ══════════════════════════════════════════════
with tab2:
    st.subheader("Inversión inicial y activos")

    num_activos = st.number_input("Nº de activos", min_value=0, max_value=20, value=2)

    activos = []
    inv_sin_igv_p0 = 0.0
    inv_con_igv_p0 = 0.0
    inv_adicional = {t: 0.0 for t in range(n)}  # inversiones en períodos > 0
    liq_sin_igv = 0.0
    liq_con_igv = 0.0

    for i in range(int(num_activos)):
        with st.expander(f"Activo {i+1}", expanded=True):
            c1, c2, c3 = st.columns(3)
            with c1:
                nombre_act = st.text_input("Nombre", key=f"act_nom_{i}", value=f"Activo {i+1}")
                valor_adq = st.number_input("Valor adquisición (sin IGV)", key=f"act_val_{i}", value=0.0,
                                            help="Salida real de caja. Usar 0 si el activo es cedido/aportado sin desembolso.")
                valor_dep_base = st.number_input("Valor base para depreciación", key=f"act_valdep_{i}", value=valor_adq,
                                                 help="Igual al de adquisición en la mayoría de casos. Distinto si el activo es cedido (ej: camión del tío) — ingresa su valor de mercado/tasación.")
                periodo_compra = st.number_input("Período de compra (0=inicial)", key=f"act_per_{i}", value=0, min_value=0, max_value=n)
            with c2:
                deprecia = st.checkbox("¿Deprecia?", key=f"act_dep_{i}", value=True)
                vida_util = st.number_input("Vida útil (años)", key=f"act_vu_{i}", value=n, min_value=1) if deprecia else n
                val_res_contable = st.number_input("Valor residual contable", key=f"act_vrc_{i}", value=0.0) if deprecia else 0.0
            with c3:
                tiene_igv_act = st.checkbox("¿Compra grava IGV?", key=f"act_igv_{i}", value=hay_igv)
                se_vende_liq = st.checkbox("¿Se vende en liquidación?", key=f"act_liq_{i}", value=True)
                if se_vende_liq:
                    usar_val_libros = st.checkbox("¿Valor libros en liq.?", key=f"act_vl_{i}", value=deprecia)
                    if not usar_val_libros:
                        val_venta_liq = st.number_input("Valor venta liq. (sin IGV)", key=f"act_vliq_{i}", value=0.0)
                    else:
                        val_venta_liq = None
                    igv_venta_liq = st.checkbox("¿Venta liq. grava IGV?", key=f"act_igvliq_{i}", value=hay_igv)
                else:
                    val_venta_liq = 0.0
                    igv_venta_liq = False
                    usar_val_libros = False

            # Acumular inversión
            if int(periodo_compra) == 0:
                inv_sin_igv_p0 += valor_adq
                if tiene_igv_act:
                    inv_con_igv_p0 += valor_adq * (1 + tasa_igv)
                else:
                    inv_con_igv_p0 += valor_adq
            else:
                t_compra = int(periodo_compra) - 1
                inv_adicional[t_compra] = inv_adicional.get(t_compra, 0.0) + valor_adq

            # Calcular valor en libros para liquidación
            if deprecia and usar_val_libros:
                dep_anual = (valor_adq - val_res_contable) / vida_util
                val_libros = valor_adq - dep_anual * n
                v_liq_final = max(val_libros, 0.0)
            elif val_venta_liq is not None:
                v_liq_final = val_venta_liq
            else:
                v_liq_final = 0.0

            if se_vende_liq:
                liq_sin_igv += v_liq_final
                if igv_venta_liq:
                    liq_con_igv += v_liq_final * (1 + tasa_igv)
                else:
                    liq_con_igv += v_liq_final

            activos.append({
                "nombre": nombre_act,
                "valor": valor_adq,
                "valor_dep": valor_dep_base,   # base real para depreciación (puede diferir de valor_adq)
                "periodo_compra": int(periodo_compra),
                "deprecia": deprecia,
                "vida_util": int(vida_util),
                "valor_residual_contable": val_res_contable,
                "tiene_igv": tiene_igv_act,
            })

    # Depreciación
    dep_por_periodo = calcular_depreciacion(activos, n)

    # Capital de trabajo
    st.subheader("Capital de trabajo")
    col_kt1, col_kt2 = st.columns(2)
    with col_kt1:
        pct_kt = st.number_input("% sobre incremento de ventas", value=10.0) / 100
    with col_kt2:
        base_kt = st.selectbox("Base para KT", ["Ventas sin IGV", "Ventas con IGV"])

    base_ventas_kt = ingresos_sin_igv if base_kt == "Ventas sin IGV" else ingresos_con_igv
    cambios_kl_lista, kl_recuperado = calcular_capital_trabajo(n, base_ventas_kt, pct_kt)

    # Costos operativos
    st.subheader("Costos operativos")
    num_costos = st.number_input("Nº de partidas de costo", min_value=1, max_value=15, value=3)

    costos_sin_igv = [0.0] * n
    costos_con_igv = [0.0] * n

    for i in range(int(num_costos)):
        with st.expander(f"Costo {i+1}", expanded=i < 3):
            c1, c2 = st.columns([2, 1])
            with c1:
                nom_costo = st.text_input("Nombre", key=f"cost_nom_{i}", value=f"Costo {i+1}")
            with c2:
                igv_costo = st.checkbox("¿Grava IGV?", key=f"cost_igv_{i}", value=False)

            cols_c = st.columns(n)
            for t in range(n):
                with cols_c[t]:
                    val_c = st.number_input(f"Per. {t+1}", key=f"cost_val_{i}_{t}", value=0.0)
                    costos_sin_igv[t] -= abs(val_c)
                    if igv_costo and hay_igv:
                        costos_con_igv[t] -= abs(val_c) * (1 + tasa_igv)
                    else:
                        costos_con_igv[t] -= abs(val_c)

    # ── TABLA RESUMEN INVERSIÓN & COSTOS ──────────────────────────
    st.divider()
    st.subheader("📊 Resumen — Inversión, Depreciación y Costos")

    # Inversión
    col_r1, col_r2 = st.columns(2)
    with col_r1:
        st.markdown("**Inversión inicial (Año 0)**")
        df_inv = pd.DataFrame({
            "Concepto": ["Inversión sin IGV", "IGV crédito fiscal (compras)", "Inversión con IGV", "Capital de trabajo (KL)"],
            "Monto": [
                f"{inv_sin_igv_p0:,.2f}",
                f"{inv_con_igv_p0 - inv_sin_igv_p0:,.2f}",
                f"{inv_con_igv_p0:,.2f}",
                f"{abs(cambios_kl_lista[0]):,.2f}",
            ]
        })
        st.dataframe(df_inv, use_container_width=True, hide_index=True)

    with col_r2:
        st.markdown("**Depreciación por período (línea recta)**")
        df_dep_tab2 = pd.DataFrame({
            "Período": etiquetas_periodos,
            "Depreciación": [f"{x:,.2f}" for x in dep_por_periodo],
        })
        st.dataframe(df_dep_tab2, use_container_width=True, hide_index=True)

    # Costos por período
    st.markdown("**Costos operativos por período**")
    df_costos = pd.DataFrame({
        "Período":           etiquetas_periodos,
        "Costos sin IGV":    [f"{abs(x):,.2f}" for x in costos_sin_igv],
        "IGV crédito (op.)": [f"{abs(costos_con_igv[t]) - abs(costos_sin_igv[t]):,.2f}" for t in range(n)],
        "Costos con IGV":    [f"{abs(x):,.2f}" for x in costos_con_igv],
    })
    st.dataframe(df_costos, use_container_width=True, hide_index=True)

    # Liquidación
    if liq_sin_igv > 0:
        st.markdown("**Liquidación de activos**")
        df_liq = pd.DataFrame({
            "Concepto": ["Valor venta sin IGV", "Valor venta con IGV"],
            "Monto": [f"{liq_sin_igv:,.2f}", f"{liq_con_igv:,.2f}"]
        })
        st.dataframe(df_liq, use_container_width=True, hide_index=True)

# ══════════════════════════════════════════════
# TAB 3: FINANCIAMIENTO
# ══════════════════════════════════════════════
with tab3:
    if hay_financiamiento:
        st.subheader("Módulo de Financiamiento Neto")
        c1, c2, c3 = st.columns(3)
        with c1:
            prestamo = st.number_input("Monto del préstamo", value=0.0, min_value=0.0)
        with c2:
            tasa_prestamo = st.number_input("Tasa de interés anual (%)", value=12.0) / 100
        with c3:
            periodos_prestamo = st.number_input("Períodos de amortización", value=n, min_value=1, max_value=n)

        ffn_data = calcular_ffn(prestamo, tasa_prestamo, int(periodos_prestamo),
                                tasa_ir, inflacion)

        # Mostrar tabla FFN
        df_ffn = pd.DataFrame({
            "Período": ["0"] + etiquetas_periodos,
            "Principal": [f"{ffn_data['prestamo']:,.2f}"] + ["-"] * n,
            "Amortización": ["-"] + [f"{x:,.2f}" for x in ffn_data["amortizacion"]],
            "Intereses (nom.)": ["-"] + [f"{x:,.2f}" for x in ffn_data["intereses_nominales"]],
            "Escudo trib.": ["-"] + [f"{x:,.2f}" for x in ffn_data["escudo_nominal"]],
            "FFN real": [f"{x:,.2f}" for x in ffn_data["ffn_real"][:n+1]],
        })
        st.dataframe(df_ffn, use_container_width=True)

        intereses_reales = ffn_data["intereses_reales"]
        escudo_real = ffn_data["escudo_real"]
        ffn_real = ffn_data["ffn_real"]
    else:
        prestamo = 0.0
        intereses_reales = [0.0] * n
        escudo_real = [0.0] * n
        ffn_real = [0.0] * (n + 1)
        st.info("No hay financiamiento externo en este proyecto.")

# ══════════════════════════════════════════════
# TAB 4: RESULTADOS — FCE y FCF
# ══════════════════════════════════════════════
with tab4:
    st.subheader("📊 Flujo de Caja Económico y Financiero")

    # IR del FCE (sin intereses, sin escudo — el FCE es independiente del financiamiento)
    ir_fce, base_imponible = calcular_ir_fce(
        n, ingresos_sin_igv_efectivos, costos_sin_igv,
        dep_por_periodo, tasa_ir, permite_perdidas
    )

    # ⚠️ Fix Bug 3: el escudo tributario NO va en el FCE.
    # El FCE representa el proyecto puro, sin efectos de financiamiento.
    # El escudo se aplica solo en el FFN y se refleja en el FCF.
    # ir_fce ya es el IR correcto para el FCE.

    # Módulo IGV
    if hay_igv:
        from calculos import calcular_modulo_igv
        pago_igv = calcular_modulo_igv(
            n,
            ingresos_sin_igv_efectivos, ingresos_con_igv,
            costos_sin_igv, costos_con_igv,
            inv_sin_igv_p0, inv_con_igv_p0,
            liq_sin_igv, liq_con_igv,
            tasa_igv
        )
    else:
        pago_igv = [0.0] * (n + 2)

    # ── CONSTRUCCIÓN DEL FCE ──────────────────────────────────────
    # ⚠️ Fix Bug 2: cuando hay IGV, se trabaja con flujos CON IGV
    # y el módulo IGV (débito - crédito) NO se suma adicionalmente
    # porque ya está implícito en la diferencia entre flujos con y sin IGV.
    # La forma correcta: usar flujos con IGV directamente, sin sumar pago_igv aparte.
    #
    # Período 0: salida de caja real (con IGV de compra) + KL + crédito fiscal inversión
    fce_p0 = -inv_con_igv_p0 + cambios_kl_lista[0] + (pago_igv[0] if hay_igv else 0.0)

    fce_periodos = []
    for t in range(n):
        kl_t = cambios_kl_lista[t + 1] if t + 1 < len(cambios_kl_lista) else 0.0
        inv_adic_t = -inv_adicional.get(t, 0.0)

        if hay_igv:
            # Flujos con IGV + módulo IGV neto del período (débito fiscal - crédito fiscal)
            # El pago_igv[t+1] es negativo cuando se paga al fisco, positivo cuando hay crédito
            fce_t = (ingresos_con_igv[t]
                     + costos_con_igv[t]
                     + ir_fce[t]          # IR sin escudo (FCE puro)
                     + kl_t
                     + pago_igv[t + 1]    # neto IGV del período operativo
                     + inv_adic_t)
        else:
            fce_t = (ingresos_sin_igv_efectivos[t]
                     + costos_sin_igv[t]
                     + ir_fce[t]
                     + kl_t
                     + inv_adic_t)
        fce_periodos.append(fce_t)

    igv_liq = pago_igv[-1] if hay_igv else 0.0
    fce_liq = (liq_con_igv if hay_igv else liq_sin_igv) + kl_recuperado + igv_liq

    fce_total = [fce_p0] + fce_periodos + [fce_liq]

    # FCF = FCE + FFN (el escudo tributario ya está dentro del FFN)
    fcf_total = []
    for t in range(len(fce_total)):
        ffn_t = ffn_real[t] if t < len(ffn_real) else 0.0
        fcf_total.append(fce_total[t] + ffn_t)

    # ── TABLA BASE IMPONIBLE E IR ─────────────────────────────────
    st.subheader("Base imponible e Impuesto a la Renta (FCE)")
    df_ir = pd.DataFrame({
        "Período":          etiquetas_periodos,
        "Ingresos s/IGV":   [f"{x:,.2f}" for x in ingresos_sin_igv_efectivos],
        "Costos s/IGV":     [f"{x:,.2f}" for x in costos_sin_igv],
        "Depreciación":     [f"{-x:,.2f}" for x in dep_por_periodo],
        "Base imponible":   [f"{x:,.2f}" for x in base_imponible],
        "IR (30%)":         [f"{x:,.2f}" for x in ir_fce],
    })
    st.dataframe(df_ir, use_container_width=True, hide_index=True)

    # ── TABLA FCE / FFN / FCF ─────────────────────────────────────
    st.subheader("Flujo de Caja Económico, Financiero Neto y del Accionista")
    etiq_completas = ["0"] + etiquetas_periodos + ["Liq."]

    df_fce = pd.DataFrame({
        "Período": etiq_completas,
        "FCE":     [f"{x:,.2f}" for x in fce_total],
        "FFN":     [f"{ffn_real[t]:,.2f}" if t < len(ffn_real) else "0.00"
                    for t in range(len(etiq_completas))],
        "FCF":     [f"{x:,.2f}" for x in fcf_total],
    })
    st.dataframe(df_fce, use_container_width=True, hide_index=True)

    # ── DEPRECIACIÓN ──────────────────────────────────────────────
    st.subheader("Depreciación por período")
    df_dep = pd.DataFrame({
        "Período":      etiquetas_periodos,
        "Depreciación": [f"{x:,.2f}" for x in dep_por_periodo],
    })
    st.dataframe(df_dep, use_container_width=True, hide_index=True)

    # Indicadores
    st.subheader("📌 Indicadores")
    col_v1, col_v2, col_v3, col_v4 = st.columns(4)

    van_fce = calcular_van(fce_total, tasa_descuento)
    van_fcf = calcular_van(fcf_total, tasa_descuento)
    try:
        tir_fce = calcular_tir(fce_total) * 100
    except Exception:
        tir_fce = float("nan")
    try:
        tir_fcf = calcular_tir(fcf_total) * 100
    except Exception:
        tir_fcf = float("nan")

    with col_v1:
        st.metric("VAN (FCE)", f"{van_fce:,.2f}")
    with col_v2:
        st.metric("TIR (FCE)", f"{tir_fce:.2f}%")
    with col_v3:
        st.metric("VAN (FCF)", f"{van_fcf:,.2f}")
    with col_v4:
        st.metric("TIR (FCF)", f"{tir_fcf:.2f}%")

# ══════════════════════════════════════════════
# TAB 5: ESTADO DE PyG
# ══════════════════════════════════════════════
with tab5:
    st.subheader("📋 Estado de Pérdidas y Ganancias")

    pyg = calcular_pyg(
        n, ingresos_pyg, costos_sin_igv,
        dep_por_periodo, intereses_reales,
        tasa_ir, permite_perdidas
    )

    rows = []
    for r in pyg:
        rows.append({
            "Período": r["periodo"],
            "Ventas": f"{r['ventas']:,.2f}",
            "Costos operativos": f"{r['costos_operativos']:,.2f}",
            "Depreciación": f"{r['depreciacion']:,.2f}",
            "Intereses": f"{r['intereses']:,.2f}",
            "Utilidad bruta": f"{r['utilidad_bruta']:,.2f}",
            "IR (30%)": f"{r['ir']:,.2f}",
            "Utilidad neta": f"{r['utilidad_neta']:,.2f}",
        })

    df_pyg = pd.DataFrame(rows)
    st.dataframe(df_pyg, use_container_width=True)

    st.caption("💡 Nota: El IR del PyG difiere del FCE cuando hay financiamiento (escudo tributario).")
