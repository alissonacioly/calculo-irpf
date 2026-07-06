import streamlit as st
import pandas as pd
import io

st.set_page_config(page_title="Demonstrativo Pericial - IRPF Multi-Tabelas", layout="wide")

# Regras estritas de CSS para isolamento e paginação perfeita do PDF
st.markdown("""
<style>
@media print {
    [data-testid="stSidebar"], [data-testid="stHeader"], [data-testid="stTabBar"],
    [data-testid="stDecoration"], [data-testid="stToolbar"], .stDeployButton,
    button, .no-print, [data-testid="stRadio"], hr { display: none !important; }
    [data-testid="stAppViewContainer"], .main, .block-container, [data-testid="stVerticalBlock"], div {
        display: block !important; width: 100% !important; padding: 0px !important; margin: 0px !important;
    }
    .tabela-judicial, .quadro-resumo {
        page-break-inside: avoid !important; break-inside: avoid !important; margin-bottom: 30px !important; width: 100% !important;
    }
    .quebra-pagina { page-break-before: always !important; break-before: page !important; }
    body { -webkit-print-color-adjust: exact !important; print-color-adjust: exact !important; background-color: #FFFFFF !important; }
}
</style>
""", unsafe_allow_html=True)

if 'dados_tabelas' not in st.session_state:
    st.session_state.dados_tabelas = {}
    st.session_state.dados_tabelas[0] = {
        "ativa": True, "ano": 2024, "rendimentos": 66927.72, "deducoes": 17800.59,
        "irrf": 3581.66, "outros_impostos": 0.0, "valor_excluido": 9584.78
    }
    for i in range(1, 9):
        st.session_state.dados_tabelas[i] = {
            "ativa": False, "ano": 2024, "rendimentos": 0.0, "deducoes": 0.0,
            "irrf": 0.0, "outros_impostos": 0.0, "valor_excluido": 0.0
        }

def obter_tabela_anual(ano_calendario):
    if ano_calendario <= 2022: return [[22847.76, 0.0, 0.0], [33919.80, 0.075, 1713.58], [45012.60, 0.15, 4257.57], [55976.16, 0.225, 7633.51], [float('inf'), 0.275, 10432.32]]
    elif ano_calendario == 2023: return [[24511.92, 0.0, 0.0], [33919.80, 0.075, 1838.39], [45012.60, 0.15, 4382.38], [55976.16, 0.225, 7758.32], [float('inf'), 0.275, 10557.13]]
    elif ano_calendario == 2024: return [[26963.20, 0.0, 0.0], [33919.80, 0.075, 2022.24], [45012.60, 0.15, 4566.23], [55976.16, 0.225, 7942.17], [float('inf'), 0.275, 10740.98]]
    elif ano_calendario == 2025: return [[28467.20, 0.0, 0.0], [33919.80, 0.075, 2135.04], [45012.60, 0.15, 4679.03], [55976.16, 0.225, 8054.97], [float('inf'), 0.275, 10853.78]]
    else: return [[29145.60, 0.0, 0.0], [33919.80, 0.075, 2185.92], [45012.60, 0.15, 4729.91], [55976.16, 0.225, 8105.85], [float('inf'), 0.275, 10904.66]]

def calcular_imposto(rend, ded, ano_calendario):
    base_calculo = max(0, rend - ded)
    tabela = obter_tabela_anual(ano_calendario)
    imp_devido = 0.0
    for limite, aliquota, parcela_deduzir in tabela:
        if base_calculo <= limite:
            imp_devido = (base_calculo * aliquota) - parcela_deduzir
            break
    imp_devido = max(0, imp_devido)
    return base_calculo, imp_devido, (imp_devido / rend) if rend > 0 else 0.0

def calcular_cenarios(dados):
    base_ap, imp_dev_ap, aliq_ap = calcular_imposto(dados["rendimentos"], dados["deducoes"], dados["ano"])
    total_pago_ap = dados["irrf"] + dados["outros_impostos"]
    saldo_ap = imp_dev_ap - total_pago_ap
    restituir_ap = abs(saldo_ap) if saldo_ap < 0 else 0.0
    pagar_ap = saldo_ap if saldo_ap > 0 else 0.0

    rend_corr = dados["rendimentos"] - dados["valor_excluido"]
    base_corr, imp_dev_corr, aliq_corr = calcular_imposto(rend_corr, dados["deducoes"], dados["ano"])
    total_pago_corr = dados["irrf"] + dados["outros_impostos"]
    saldo_corr = imp_dev_corr - total_pago_corr
    restituir_corr = abs(saldo_corr) if saldo_corr < 0 else 0.0
    pagar_corr = saldo_corr if saldo_corr > 0 else 0.0

    if restituir_ap > 0 and restituir_corr > 0: diferenca = restituir_corr - restituir_ap
    elif pagar_ap > 0 and pagar_corr > 0: diferenca = pagar_ap - pagar_corr
    elif pagar_ap > 0 and restituir_corr > 0: diferenca = pagar_ap + restituir_corr
    else: diferenca = (restituir_corr - restituir_ap) + (pagar_ap - pagar_corr)
    
    return {
        "base_ap": base_ap, "imp_dev_ap": imp_dev_ap, "aliq_ap": aliq_ap, 
        "total_pago_ap": total_pago_ap, "restituir_ap": restituir_ap, "pagar_ap": pagar_ap,
        "rend_corr": rend_corr, "base_corr": base_corr, "imp_dev_corr": imp_dev_corr, 
        "aliq_corr": aliq_corr, "total_pago_corr": total_pago_corr, 
        "restituir_corr": restituir_corr, "pagar_corr": pagar_corr, "diferenca": diferenca
    }

def fmt_br(val): return f"R$ {val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
def fmt_pct(val): return f"{val*100:,.2f}%".replace(".", ",")

def gerar_html_tabela(id_tab, dados, aplicar_quebra=False):
    tipo_tributacao = "Tributação Simplificada" if dados["deducoes"] < 16754.34 else "Tributação por Deduções Legais"
    c = calcular_cenarios(dados)
    classe_quebra = "quebra-pagina" if aplicar_quebra else ""

    html = f"""
    <style>
        .tabela-judicial {{ width: 100%; border-collapse: collapse; font-family: 'Segoe UI', Arial, sans-serif; font-size: 13px; border: 1px solid #1E293B; margin-bottom: 35px; background-color: #FFFFFF; }}
        .tabela-judicial th, .tabela-judicial td {{ border: 1px solid #CBD5E1; padding: 10px 14px; color: #0F172A; }}
        .tabela-judicial tr:nth-child(even) {{ background-color: #F8FAFC; }}
        .tabela-judicial tr:nth-child(odd) {{ background-color: #FFFFFF; }}
        .hdr-principal {{ background-color: #0F1E36 !important; color: #FFFFFF !important; font-weight: 600; text-align: center !important; font-size: 16px; letter-spacing: 0.5px; }}
        .hdr-sub {{ background-color: #1E293B !important; color: #FFFFFF !important; text-align: center !important; font-size: 14px !important; font-weight: 500; }}
        .hdr-colunas {{ background-color: #F1F5F9 !important; font-weight: bold; text-align: center !important; color: #334155 !important; }}
        .num {{ text-align: right; font-family: monospace; font-size: 14px; }}
        .num-center {{ text-align: center; font-family: monospace; font-size: 14px; }}
        .destaque-excluido {{ color: #C2410C !important; font-weight: bold; font-size: 14px; background-color: #FFF7ED !important; }}
        .rodape-total {{ background-color: #E2E8F0 !important; font-weight: bold; font-size: 13px; text-transform: uppercase; }}
        .rodape-valor {{ background-color: #F0FDF4 !important; color: #15803D !important; font-weight: bold; font-size: 15px; text-align: right !important; font-family: monospace; }}
    </style>
    <table class="tabela-judicial {classe_quebra}">
        <tr><th colspan="4" class="hdr-principal">DEMONSTRATIVO DE RECOMPOSIÇÃO DA BASE DE CÁLCULO DO IMPOSTO DE RENDA — ANEXO {id_tab}</th></tr>
        <tr><td colspan="4" class="hdr-sub">Exercício {dados['ano']+1} — Ano-Calendário {dados['ano']} — Regime: {tipo_tributacao}</td></tr>
        <tr>
            <td class="hdr-colunas" style="width: 40%;">DESCRIÇÃO DA RÚBRICA</td>
            <td class="hdr-colunas" style="width: 20%;">DIRF APRESENTADA (1º CÁLCULO)</td>
            <td class="hdr-colunas" style="width: 20%;">VALORES EXCLUÍDOS / RETIFICADOS</td>
            <td class="hdr-colunas" style="width: 20%;">DIRF CORRIGIDA (2º CÁLCULO)</td>
        </tr>
        <tr><td>Total de Rendimentos Tributáveis</td><td class="num">{fmt_br(dados['rendimentos'])}</td><td class="num-center destaque-excluido">{fmt_br(dados['valor_excluido'])}</td><td class="num"><b>{fmt_br(c['rend_corr'])}</b></td></tr>
        <tr><td>Deduções de Imposto</td><td class="num">{fmt_br(dados['deducoes'])}</td><td class="num-center" style="color: #CBD5E1;">—</td><td class="num">{fmt_br(dados['deducoes'])}</td></tr>
        <tr><td><b>Base de Cálculo do Imposto</b></td><td class="num">{fmt_br(c['base_ap'])}</td><td class="num-center" style="color: #CBD5E1;">—</td><td class="num"><b>{fmt_br(c['base_corr'])}</b></td></tr>
        <tr><td>Total do Imposto Devido (Tabela Progressiva)</td><td class="num">{fmt_br(c['imp_dev_ap'])}</td><td class="num-center" style="color: #CBD5E1;">—</td><td class="num">{fmt_br(c['imp_dev_corr'])}</td></tr>
        <tr><td>Alíquota Efetiva (%)</td><td class="num">{fmt_pct(c['aliq_ap'])}</td><td class="num-center" style="color: #CBD5E1;">—</td><td class="num">{fmt_pct(c['aliq_corr'])}</td></tr>
        <tr><td>Imposto de Renda Retido na Fonte (IRRF)</td><td class="num">{fmt_br(dados['irrf'])}</td><td class="num-center" style="color: #CBD5E1;">—</td><td class="num">{fmt_br(dados['irrf'])}</td></tr>
        <tr><td>Outros Impostos Pagos (Carnê-Leão / Complementar)</td><td class="num">{fmt_br(dados['outros_impostos'])}</td><td class="num-center" style="color: #CBD5E1;">—</td><td class="num">{fmt_br(dados['outros_impostos'])}</td></tr>
        <tr><td><b>Total dos Impostos Pagos</b></td><td class="num">{fmt_br(c['total_pago_ap'])}</td><td class="num-center" style="color: #CBD5E1;">—</td><td class="num"><b>{fmt_br(c['total_pago_corr'])}</b></td></tr>
        <tr><td>Imposto a Restituir</td><td class="num" style="color: #1E3A8A;">{fmt_br(c['restituir_ap'])}</td><td class="num-center" style="color: #CBD5E1;">—</td><td class="num" style="color: #1E3A8A;">{fmt_br(c['restituir_corr'])}</td></tr>
        <tr><td>Saldo de Imposto a Pagar</td><td class="num" style="color: #991B1B;">{fmt_br(c['pagar_ap'])}</td><td class="num-center" style="color: #CBD5E1;">—</td><td class="num" style="color: #991B1B;">{fmt_br(c['pagar_corr'])}</td></tr>
        <tr><td colspan="3" class="rodape-total" style="text-align: center;">Diferença Líquida a Restituir / Reflexo Financeiro do Anexo</td><td class="rodape-valor">{fmt_br(c['diferenca'])}</td></tr>
    </table>
    """
    return html, c['diferenca']

# --- FUNÇÃO GERADORA DE EXCEL FORMATADO ---
def gerar_excel_bytes(tabelas_selecionadas):
    output = io.BytesIO()
    workbook = pd.ExcelWriter(output, engine='xlsxwriter')
    
    for i, idx in enumerate(tabelas_selecionadas):
        dados = st.session_state.dados_tabelas[idx]
        c = calcular_cenarios(dados)
        tipo_tributacao = "Tributação Simplificada" if dados["deducoes"] < 16754.34 else "Tributação por Deduções Legais"
        
        sheet_name = f"Anexo {idx+1}"
        df_vazio = pd.DataFrame()
        df_vazio.to_excel(workbook, sheet_name=sheet_name, index=False)
        worksheet = workbook.sheets[sheet_name]
        
        # Oculta linhas de grade nativas do Excel para visualização pericial limpa
        worksheet.hide_gridlines(2)
        worksheet.set_column('A:A', 48)
        worksheet.set_column('B:D', 25)

        # Definição dos Estilos (Cores idênticas ao PDF web)
        wb = workbook.book
        f_title = wb.add_format({'bold': True, 'bg_color': '#0F1E36', 'font_color': '#FFFFFF', 'align': 'center', 'valign': 'vcenter', 'border': 1})
        f_sub = wb.add_format({'bold': False, 'bg_color': '#1E293B', 'font_color': '#FFFFFF', 'align': 'center', 'valign': 'vcenter', 'border': 1})
        f_col = wb.add_format({'bold': True, 'bg_color': '#F1F5F9', 'font_color': '#334155', 'align': 'center', 'valign': 'vcenter', 'border': 1})
        
        f_num = wb.add_format({'num_format': 'R$ #,##0.00', 'align': 'right', 'border': 1, 'font_name': 'Courier New'})
        f_num_bold = wb.add_format({'num_format': 'R$ #,##0.00', 'align': 'right', 'border': 1, 'bold': True, 'font_name': 'Courier New'})
        f_pct = wb.add_format({'num_format': '0.00%', 'align': 'right', 'border': 1, 'font_name': 'Courier New'})
        f_excluido = wb.add_format({'num_format': 'R$ #,##0.00', 'bg_color': '#FFF7ED', 'font_color': '#C2410C', 'bold': True, 'align': 'center', 'border': 1, 'font_name': 'Courier New'})
        f_vazio = wb.add_format({'align': 'center', 'font_color': '#CBD5E1', 'border': 1})
        
        f_rodape = wb.add_format({'bold': True, 'bg_color': '#E2E8F0', 'align': 'center', 'valign': 'vcenter', 'border': 1})
        f_rodape_val = wb.add_format({'num_format': 'R$ #,##0.00', 'bg_color': '#F0FDF4', 'font_color': '#15803D', 'bold': True, 'align': 'right', 'border': 1, 'font_name': 'Courier New'})
        f_text = wb.add_format({'border': 1})
        f_text_bold = wb.add_format({'bold': True, 'border': 1})

        # Escrevendo no Excel (Célula a Célula)
        r = 1 # Linha inicial
        worksheet.merge_range(r, 0, r, 3, f"DEMONSTRATIVO DE RECOMPOSIÇÃO DA BASE DE CÁLCULO DO IMPOSTO DE RENDA — ANEXO {idx+1}", f_title)
        r += 1
        worksheet.merge_range(r, 0, r, 3, f"Exercício {dados['ano']+1} — Ano-Calendário {dados['ano']} — Regime: {tipo_tributacao}", f_sub)
        r += 1
        headers = ["DESCRIÇÃO DA RÚBRICA", "DIRF APRESENTADA (1º CÁLCULO)", "VALORES EXCLUÍDOS / RETIFICADOS", "DIRF CORRIGIDA (2º CÁLCULO)"]
        worksheet.write_row(r, 0, headers, f_col)
        
        def escrever_linha(linha, desc, v1, v2, v3, f_v1, f_v2, f_v3, bold_desc=False):
            worksheet.write(linha, 0, desc, f_text_bold if bold_desc else f_text)
            worksheet.write(linha, 1, v1, f_v1)
            if v2 == "—": worksheet.write(linha, 2, "—", f_vazio)
            else: worksheet.write(linha, 2, v2, f_v2)
            worksheet.write(linha, 3, v3, f_v3)

        r += 1; escrever_linha(r, "Total de Rendimentos Tributáveis", dados['rendimentos'], dados['valor_excluido'], c['rend_corr'], f_num, f_excluido, f_num_bold)
        r += 1; escrever_linha(r, "Deduções de Imposto", dados['deducoes'], "—", dados['deducoes'], f_num, f_vazio, f_num)
        r += 1; escrever_linha(r, "Base de Cálculo do Imposto", c['base_ap'], "—", c['base_corr'], f_num, f_vazio, f_num_bold, bold_desc=True)
        r += 1; escrever_linha(r, "Total do Imposto Devido (Tabela Progressiva)", c['imp_dev_ap'], "—", c['imp_dev_corr'], f_num, f_vazio, f_num)
        r += 1; escrever_linha(r, "Alíquota Efetiva (%)", c['aliq_ap'], "—", c['aliq_corr'], f_pct, f_vazio, f_pct)
        r += 1; escrever_linha(r, "Imposto de Renda Retido na Fonte (IRRF)", dados['irrf'], "—", dados['irrf'], f_num, f_vazio, f_num)
        r += 1; escrever_linha(r, "Outros Impostos Pagos (Carnê-Leão / Complementar)", dados['outros_impostos'], "—", dados['outros_impostos'], f_num, f_vazio, f_num)
        r += 1; escrever_linha(r, "Total dos Impostos Pagos", c['total_pago_ap'], "—", c['total_pago_corr'], f_num, f_vazio, f_num_bold, bold_desc=True)
        
        # Formatações condicionais visuais de saída
        f_rest = wb.add_format({'num_format': 'R$ #,##0.00', 'font_color': '#1E3A8A', 'align': 'right', 'border': 1, 'font_name': 'Courier New'})
        f_pagar = wb.add_format({'num_format': 'R$ #,##0.00', 'font_color': '#991B1B', 'align': 'right', 'border': 1, 'font_name': 'Courier New'})
        
        r += 1; escrever_linha(r, "Imposto a Restituir", c['restituir_ap'], "—", c['restituir_corr'], f_rest, f_vazio, f_rest)
        r += 1; escrever_linha(r, "Saldo de Imposto a Pagar", c['pagar_ap'], "—", c['pagar_corr'], f_pagar, f_vazio, f_pagar)
        
        r += 1
        worksheet.merge_range(r, 0, r, 2, "Diferença Líquida a Restituir / Reflexo Financeiro do Anexo", f_rodape)
        worksheet.write(r, 3, c['diferenca'], f_rodape_val)

    workbook.close()
    return output.getvalue()

# --- INTERFACE DE ABAS ---
abas = st.tabs([f"Anexo {i+1}" for i in range(9)] + ["📄 Exportação (PDF / Excel)"])

for i in range(9):
    with abas[i]:
        st.subheader(f"Entrada de Parâmetros Contábeis — Anexo {i+1}")
        
        ativa = st.checkbox("Ativar / Incluir este Anexo no Relatório", value=st.session_state.dados_tabelas[i]["ativa"], key=f"check_ativa_{i}")
        st.session_state.dados_tabelas[i]["ativa"] = ativa
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.session_state.dados_tabelas[i]["ano"] = st.number_input("Ano Calendário", min_value=2016, max_value=2030, value=st.session_state.dados_tabelas[i]["ano"], step=1, key=f"input_ano_{i}")
            st.session_state.dados_tabelas[i]["rendimentos"] = st.number_input("Total Rendimentos Tributáveis (R$)", value=st.session_state.dados_tabelas[i]["rendimentos"], step=100.0, key=f"input_rend_{i}")
        with col2:
            st.session_state.dados_tabelas[i]["deducoes"] = st.number_input("Deduções de Imposto (R$)", value=st.session_state.dados_tabelas[i]["deducoes"], step=100.0, key=f"input_ded_{i}")
            st.session_state.dados_tabelas[i]["irrf"] = st.number_input("Imposto Retido na Fonte (R$)", value=st.session_state.dados_tabelas[i]["irrf"], step=100.0, key=f"input_irrf_{i}")
        with col3:
            st.session_state.dados_tabelas[i]["outros_impostos"] = st.number_input("Outros Impostos Pagos (R$)", value=st.session_state.dados_tabelas[i]["outros_impostos"], step=100.0, key=f"input_outros_{i}")
            st.session_state.dados_tabelas[i]["valor_excluido"] = st.number_input("Valores Excluídos no 2º Cálculo (R$)", value=st.session_state.dados_tabelas[i]["valor_excluido"], step=100.0, key=f"input_excl_{i}")
        
        st.write("---")
        if ativa:
            html_visualizacao, _ = gerar_html_tabela(i+1, st.session_state.dados_tabelas[i])
            st.markdown(html_visualizacao, unsafe_allow_html=True)
        else:
            st.info(f"O Anexo {i+1} está desmarcado.")

with abas[9]:
    st.markdown('<h3 class="no-print">Painel de Exportação e Impressão Forense</h3>', unsafe_allow_html=True)
    
    filtro_impressao = st.radio("Escopo de Exportação:", ("Exibir apenas tabelas ativas/preenchidas", "Exibir todas as 9 tabelas"), index=0, key="filtro_print")
    exibir_resumo_pdf = st.checkbox("Incluir Quadro de Resumo Executivo", value=False)
    forcar_uma_por_pagina = st.checkbox("Forçar quebra de página automática no PDF (Evita cortes)", value=True)
    
    # Identificar quais abas vão para a exportação
    tabelas_selecionadas = []
    for i in range(9):
        if filtro_impressao == "Exibir todas as 9 tabelas":
            tabelas_selecionadas.append(i)
        elif st.session_state.dados_tabelas[i]["ativa"]:
            tabelas_selecionadas.append(i)

    st.markdown('<hr class="no-print">', unsafe_allow_html=True)
    
    # Organização dos Botões Lado a Lado
    col_btn1, col_btn2 = st.columns([1, 3])
    with col_btn1:
        st.markdown("""
            <button class="no-print" onclick="window.print()" style="padding: 10px 20px; background-color: #0F1E36; color: white; border: none; border-radius: 5px; cursor: pointer; font-weight: bold; width: 100%;">
                🖨️ Gerar PDF
            </button>
        """, unsafe_allow_html=True)
    
    with col_btn2:
        if tabelas_selecionadas:
            excel_bytes = gerar_excel_bytes(tabelas_selecionadas)
            st.download_button(
                label="📊 Baixar Tabelas em Excel (.xlsx)",
                data=excel_bytes,
                file_name="Laudo_IRPF_Calculos.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

    st.markdown('<br class="no-print">', unsafe_allow_html=True)

    # --- RENDERIZAÇÃO WEB/PDF ---
    total_acumulado = 0.0
    linhas_resumo = []
    
    for count, idx in enumerate(tabelas_selecionadas):
        dados_aba = st.session_state.dados_tabelas[idx]
        
        deve_quebrar = False
        if forcar_uma_por_pagina:
            if exibir_resumo_pdf: deve_quebrar = True
            elif count > 0: deve_quebrar = True
                
        html_bloco, reflexo = gerar_html_tabela(idx+1, dados_aba, aplicar_quebra=deve_quebrar)
        
        if dados_aba["ativa"]:
            total_acumulado += reflexo
            linhas_resumo.append(f"<tr><td style='border:1px solid #CBD5E1; padding:8px; text-align:center;'>Anexo {idx+1}</td><td style='border:1px solid #CBD5E1; padding:8px; text-align:center;'>{dados_aba['ano']}</td><td style='border:1px solid #CBD5E1; padding:8px; text-align:right; font-family:monospace;'>{fmt_br(dados_aba['rendimentos'])}</td><td style='border:1px solid #CBD5E1; padding:8px; text-align:right; font-family:monospace; color:#C2410C; font-weight:bold;'>{fmt_br(dados_aba['valor_excluido'])}</td><td style='border:1px solid #CBD5E1; padding:8px; text-align:right; font-family:monospace; font-weight:bold; color:#15803D; background-color:#F0FDF4;'>{fmt_br(reflexo)}</td></tr>")
        
        # Impressão do Resumo Executivo (Se marcado e se for a primeira passagem do loop)
        if count == 0 and exibir_resumo_pdf and linhas_resumo:
            st.markdown(f"""
            <div class="quadro-resumo" style='background-color:#FFFFFF; padding:22px; border:1px solid #0F172A; margin-bottom:35px;'>
                <h3 style='color:#0F1E36; margin-top:0; border-bottom:2px solid #0F1E36; padding-bottom:6px; font-size:15px;'>QUADRO DE RESUMO EXECUTIVO</h3>
                <table style='width:100%; border-collapse:collapse; font-size:13px;'>
                    <tr style='background-color:#F1F5F9;'><th style='border:1px solid #CBD5E1; padding:10px;'>ANEXO</th><th style='border:1px solid #CBD5E1; padding:10px;'>ANO</th><th style='border:1px solid #CBD5E1; padding:10px;'>RENDIMENTOS</th><th style='border:1px solid #CBD5E1; padding:10px;'>EXCLUÍDOS</th><th style='border:1px solid #CBD5E1; padding:10px;'>A RESTITUIR</th></tr>
                    {"".join(linhas_resumo)}
                    <tr style='background-color:#E2E8F0; font-weight:bold; font-size:14px;'><td colspan='4' style='border:1px solid #CBD5E1; padding:12px; text-align:center;'>TOTAL CONSOLIDADO</td><td style='border:1px solid #CBD5E1; padding:12px; text-align:right; font-family:monospace; color:#15803D; background-color:#DCFCE7;'>{fmt_br(total_acumulado)}</td></tr>
                </table>
            </div>
            """, unsafe_allow_html=True)
            
        st.markdown(html_bloco, unsafe_allow_html=True)
    
    if not tabelas_selecionadas:
        st.warning("Nenhum demonstrativo selecionado.")