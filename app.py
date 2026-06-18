import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import math
import re
import os
import io
import zipfile
import json
from sympy import symbols
from sympy.logic import SOPform
import schemdraw
import schemdraw.elements as elm

# 1. 設定網頁基本屬性
st.set_page_config(layout="wide", page_title="循序邏輯電路設計系統 | 終極版")

st.title('⚡ 循序邏輯電路設計自動化系統 (Ultimate Edition)')
st.markdown("**(Sequential Circuit Design & Simulation System)**")

# ==========================================
st.info("👨‍💻 **系統開發者：1140551 卓承諭** | 🏆 前後端分離架構：Python 邏輯運算核心 + JS 前端互動渲染")
# ==========================================
st.divider()

col1, col2 = st.columns([1, 1.5]) 

with col1:
    st.header("⚙️ 參數設定 (Settings)")
    model_type = st.selectbox("1. MODEL TYPE:", ["Mealy Model", "Moore Model"])
    ff_type = st.selectbox("2. FLIP-FLOP TYPE:", ["JK Flip-Flop", "T Flip-Flop", "D Flip-Flop", "SR Flip-Flop"])
    
    col_var1, col_var2 = st.columns(2)
    with col_var1:
        in_var = st.text_input("3. INPUT 變數代號:", value="X", max_chars=2).upper().strip()
        if not in_var: in_var = "X" 
    with col_var2:
        out_var = st.text_input("4. OUTPUT 變數代號:", value="Z", max_chars=2).upper().strip()
        if not out_var: out_var = "Z" 
    
    st.header("📝 狀態表輸入 (State Table Input)")
    st.caption(f"💡 提示：目前的輸入變數為 **{in_var}**，輸出變數為 **{out_var}**。")
    
    default_data = pd.DataFrame({
        "Present State": ["A", "A", "B", "B", "C", "C", "", "", "", ""],
        "Input": ["0", "1", "0", "1", "0", "1", "", "", "", ""],
        "Next State": ["A", "B", "C", "A", "A", "C", "", "", "", ""],
        "Output": ["0", "0", "1", "0", "1", "1", "", "", "", ""]
    })
    
    edited_df = st.data_editor(default_data, num_rows="dynamic", use_container_width=True)
    generate_btn = st.button("🚀 GENERATE ALL (生成完整系統分析)", use_container_width=True, type="primary")

with col2:
    if generate_btn:
        state_data = []
        col_keys = list(edited_df.columns)
        for index, row in edited_df.iterrows():
            p_s = str(row[col_keys[0]]).strip()
            x_v = str(row[col_keys[1]]).strip()
            n_s = str(row[col_keys[2]]).strip()
            z_v = str(row[col_keys[3]]).strip()
            if p_s and x_v and n_s and z_v:
                state_data.append({'Present': p_s, 'Input': x_v, 'Next': n_s, 'Output': z_v})
        
        if not state_data:
            st.warning("⚠️ 請先在左側表格填寫完整的狀態資料！")
        else:
            tab1, tab2, tab3, tab4, tab5 = st.tabs(["📊 方程式與卡諾圖", "🖼️ 架構電路圖", "🔄 狀態圖 (JS互動)", "📈 波形圖 (D3.js)", "💻 Verilog 程式碼"])
            
            unique_states = []
            for data in state_data:
                if data['Present'] not in unique_states: unique_states.append(data['Present'])
                if data['Next'] not in unique_states: unique_states.append(data['Next'])
            
            num_states = len(unique_states)
            num_vars = math.ceil(math.log2(num_states)) if num_states > 1 else 1
            state_map = {state: format(i, f'0{num_vars}b') for i, state in enumerate(unique_states)}

            equations_data = {}
            def init_ff(name): equations_data[name] = {'minterms': [], 'dontcares': []}

            if "JK" in ff_type:
                for i in range(num_vars - 1, -1, -1): init_ff(f'J{i}'); init_ff(f'K{i}')
            elif "T" in ff_type:
                for i in range(num_vars - 1, -1, -1): init_ff(f'T{i}')
            elif "D" in ff_type:
                for i in range(num_vars - 1, -1, -1): init_ff(f'D{i}')
            elif "SR" in ff_type:
                for i in range(num_vars - 1, -1, -1): init_ff(f'S{i}'); init_ff(f'R{i}')
            init_ff(out_var) 

            defined_minterms = set()
            for data in state_data:
                x_val = int(data['Input'])
                p_bin = state_map[data['Present']]
                n_bin = state_map[data['Next']]
                z_val = int(data['Output'])
                
                bin_str = str(x_val) + p_bin
                minterm_idx = int(bin_str, 2)
                defined_minterms.add(minterm_idx)
                
                if z_val == 1: equations_data[out_var]['minterms'].append(minterm_idx)
                    
                for i in range(num_vars):
                    p_bit = int(p_bin[i])
                    n_bit = int(n_bin[i])
                    ff_idx = num_vars - 1 - i 
                    
                    if "JK" in ff_type:
                        if p_bit == 0 and n_bit == 0: equations_data[f'K{ff_idx}']['dontcares'].append(minterm_idx)
                        elif p_bit == 0 and n_bit == 1: equations_data[f'J{ff_idx}']['minterms'].append(minterm_idx); equations_data[f'K{ff_idx}']['dontcares'].append(minterm_idx)
                        elif p_bit == 1 and n_bit == 0: equations_data[f'J{ff_idx}']['dontcares'].append(minterm_idx); equations_data[f'K{ff_idx}']['minterms'].append(minterm_idx)
                        elif p_bit == 1 and n_bit == 1: equations_data[f'J{ff_idx}']['dontcares'].append(minterm_idx)
                    elif "T" in ff_type:
                        if p_bit != n_bit: equations_data[f'T{ff_idx}']['minterms'].append(minterm_idx)
                    elif "D" in ff_type:
                        if n_bit == 1: equations_data[f'D{ff_idx}']['minterms'].append(minterm_idx)
                    elif "SR" in ff_type:
                        if p_bit == 0 and n_bit == 0: equations_data[f'R{ff_idx}']['dontcares'].append(minterm_idx)
                        elif p_bit == 0 and n_bit == 1: equations_data[f'S{ff_idx}']['minterms'].append(minterm_idx)
                        elif p_bit == 1 and n_bit == 0: equations_data[f'R{ff_idx}']['minterms'].append(minterm_idx)
                        elif p_bit == 1 and n_bit == 1: equations_data[f'S{ff_idx}']['dontcares'].append(minterm_idx)

            total_minterms = 2 ** (num_vars + 1)
            for m in range(total_minterms):
                if m not in defined_minterms:
                    for eq_name in equations_data.keys(): equations_data[eq_name]['dontcares'].append(m)

            var_list = [in_var] + [f'Q{num_vars-1-i}' for i in range(num_vars)]
            sym_vars = symbols(' '.join(var_list))
            if len(var_list) == 1: sym_vars = [sym_vars]
            
            eq_strings = {}
            output1_display = [] 
            report_text = f"循序邏輯電路設計報告\n開發者：1140551 卓承諭\n{'='*30}\n\n[1] 系統設定:\n- Model: {model_type}\n- Flip-Flop: {ff_type}\n- Input Var: {in_var}\n- Output Var: {out_var}\n\n[2] 輸入方程式:\n"

            for eq_name, data in equations_data.items():
                if eq_name == out_var: continue
                simplified = SOPform(sym_vars, data['minterms'], data['dontcares'])
                eq_str = str(simplified).replace('&', '·').replace('|', '+')
                eq_str = re.sub(r'~([A-Za-z0-9_]+)', r"\1'", eq_str) 
                if eq_str in ["False", "True"]: eq_str = "0" if eq_str == "False" else "1"
                eq_strings[eq_name] = eq_str
                output1_display.append({"Flip-Flop": f"FF for Q{eq_name[1:]}", "Input": eq_name, "Equation": f"{eq_name} = {eq_str}"})
                report_text += f"{eq_name} = {eq_str}\n"

            simplified_out = SOPform(sym_vars, equations_data[out_var]['minterms'], equations_data[out_var]['dontcares'])
            out_str = str(simplified_out).replace('&', '·').replace('|', '+')
            out_str = re.sub(r'~([A-Za-z0-9_]+)', r"\1'", out_str)
            if out_str in ["False", "True"]: out_str = "0" if out_str == "False" else "1"
            eq_strings[out_var] = out_str
            output1_display.append({"Flip-Flop": "Output Signal", "Input": out_var, "Equation": f"{out_var} = {out_str}"})
            report_text += f"\n[3] 輸出方程式:\n{out_var} = {out_str}\n"

            # =================================================================
            # TAB 1: 方程式與卡諾圖
            # =================================================================
            with tab1:
                st.dataframe(pd.DataFrame(output1_display), use_container_width=True, hide_index=True)
                with st.expander("🔍 點我展開：查看背後的卡諾圖 (K-Maps)"):
                    total_vars = num_vars + 1 
                    if total_vars <= 4:
                        kmap_cols = st.columns(3) 
                        kmap_idx = 0
                        if total_vars == 2: rows, cols, r_name, c_name = ['0', '1'], ['0', '1'], in_var, "Q0"
                        elif total_vars == 3: rows, cols, r_name, c_name = ['0', '1'], ['00', '01', '11', '10'], in_var, "Q1 Q0"
                        elif total_vars == 4: rows, cols, r_name, c_name = ['00', '01', '11', '10'], ['00', '01', '11', '10'], f"{in_var} Q2", "Q1 Q0"

                        for eq_name, data in equations_data.items():
                            with kmap_cols[kmap_idx % 3]:
                                html_table = f"<div style='text-align:center'><b>{eq_name}</b> <br><span style='font-size:0.8em; color:gray'>列({r_name}) / 欄({c_name})</span></div>"
                                html_table += "<table style='width:100%; text-align:center; border-collapse:collapse; border:1px solid #ddd; margin-bottom:15px;'>"
                                html_table += f"<tr style='background:#f0f2f6;'><th style='border:1px solid #ddd;'></th>"
                                for c in cols: html_table += f"<th style='border:1px solid #ddd;'>{c}</th>"
                                html_table += "</tr>"
                                for r in rows:
                                    html_table += f"<tr><th style='background:#f0f2f6; border:1px solid #ddd;'>{r}</th>"
                                    for c in cols:
                                        m = int(r + c, 2)
                                        val = '1' if m in data['minterms'] else ('X' if m in data['dontcares'] else '0')
                                        color, weight, bg = ('#e74c3c', 'bold', '#ffeaea') if val == '1' else (('#95a5a6', 'normal', 'transparent') if val == 'X' else ('#2c3e50', 'normal', 'transparent'))
                                        html_table += f"<td style='border:1px solid #ddd; color:{color}; font-weight:{weight}; background:{bg};'>{val}</td>"
                                    html_table += "</tr>"
                                html_table += "</table>"
                                st.markdown(html_table, unsafe_allow_html=True)
                            kmap_idx += 1
                    else:
                        st.info("⚠️ 變數超過 4 個，省略卡諾圖視覺化。")

            # =================================================================
            # TAB 2: 🛡️ 電路圖 (加上絕對防禦的防崩潰機制)
            # =================================================================
            with tab2:
                with st.spinner('繪製高質感架構圖中...'):
                    # 將畫圖邏輯全部包進 try...except 裡面
                    try:
                        with schemdraw.Drawing(show=False) as d:
                            d.config(fontsize=13, unit=2.5, lw=2)
                            x_offset = 0
                            global_clk_y = -5
                            clk_length = max(0.1, (num_vars - 1) * 14 + 2)
                            d += elm.Line().right().at((0, global_clk_y)).length(clk_length).label('Global CLK', 'left', color='#d35400', fontsize=14)
                            
                            for i in range(num_vars):
                                idx = num_vars - 1 - i
                                pins = [elm.IcPin(name='CLK', side='bottom')]
                                
                                if "JK" in ff_type: pins.extend([elm.IcPin(name='J', side='left'), elm.IcPin(name='K', side='left')])
                                elif "T" in ff_type: pins.append(elm.IcPin(name='T', side='left'))
                                elif "D" in ff_type: pins.append(elm.IcPin(name='D', side='left'))
                                elif "SR" in ff_type: pins.extend([elm.IcPin(name='S', side='left'), elm.IcPin(name='R', side='left')])
                                    
                                pins.extend([elm.IcPin(name='Q', side='right'), elm.IcPin(name='Qbar', side='right')])
                                
                                ff = elm.Ic(pins=pins, w=4, h=5, fill='#f4f6f7').at((x_offset, 0)).label(f'{ff_type}\n(Q{idx})', 'top')
                                d += ff
                                d += elm.Line().down().at(ff.CLK).toy(global_clk_y)
                                d += elm.Dot().at((ff.CLK[0], global_clk_y)).color('#d35400')
                                
                                if "JK" in ff_type:
                                    d += elm.Line().left().at(ff.J).length(3).label(f"J{idx} = {eq_strings.get(f'J{idx}', '0')}", 'left', color='#2980b9')
                                    d += elm.Line().left().at(ff.K).length(3).label(f"K{idx} = {eq_strings.get(f'K{idx}', '0')}", 'left', color='#2980b9')
                                elif "T" in ff_type:
                                    d += elm.Line().left().at(ff.T).length(3).label(f"T{idx} = {eq_strings.get(f'T{idx}', '0')}", 'left', color='#2980b9')
                                elif "D" in ff_type:
                                    d += elm.Line().left().at(ff.D).length(3).label(f"D{idx} = {eq_strings.get(f'D{idx}', '0')}", 'left', color='#2980b9')
                                elif "SR" in ff_type:
                                    d += elm.Line().left().at(ff.S).length(3).label(f"S{idx} = {eq_strings.get(f'S{idx}', '0')}", 'left', color='#2980b9')
                                    d += elm.Line().left().at(ff.R).length(3).label(f"R{idx} = {eq_strings.get(f'R{idx}', '0')}", 'left', color='#2980b9')
                                
                                d += elm.Line().right().at(ff.Q).length(2).label(f"Q{idx}", 'right', color='#c0392b')
                                d += elm.Line().right().at(ff.Qbar).length(2).label(f"Q{idx}'", 'right', color='#c0392b')
                                x_offset += 14 
                                
                            # 使用最安全、最標準的寫法來呈現 Output
                            if out_var in eq_strings:
                                out_x = x_offset - 6 
                                d += elm.Dot().at((out_x, -2.5)).color('#27ae60')
                                d += elm.Line().right().at((out_x, -2.5)).length(3).label(f"Output {out_var} = {eq_strings[out_var]}", 'right', color='#27ae60', fontsize=14)
                                
                            img_path = 'web_circuit_diagram.png'
                            d.save(img_path)
                        
                        if os.path.exists(img_path): 
                            st.image(img_path, use_container_width=True)
                            st.caption(f"💡 **架構說明：** 為了保持骨架清晰，輸出 '{out_var}' 的組合邏輯連線已省略。詳細的邏輯閘推導請見「方程式」或「Verilog 程式碼」分頁。")
                    except Exception as e:
                        # 萬一 schemdraw 再出包，系統會在這裡把它攔下來，並印出錯誤訊息，但絕對不會中斷後面的程式！
                        st.error(f"⚠️ 電路圖繪製套件 (schemdraw) 發生相容性錯誤：`{str(e)}`")
                        st.info("💡 請放心，這完全不影響您的互動式狀態圖、波形模擬與報告下載！系統已為您跳過此圖的渲染。")

            # =================================================================
            # TAB 3: 🌟 互動式 JS 狀態轉換圖 🌟
            # =================================================================
            with tab3:
                st.markdown("這是系統為您逆向工程推導出的**狀態轉換圖 (State Machine)**：")
                st.caption("✨ **互動提示：** 您可以用滑鼠**點擊拖曳圓圈**、**滾動放大縮小**！這是由您的瀏覽器透過 JavaScript 原生渲染的互動式圖表。")
                
                vis_nodes = [{"id": s, "label": f"{s}\n({state_map[s]})", "shape": "circle", "color": "#D6EAF8", "font": {"size": 18, "face": "Helvetica"}} for s in unique_states]
                
                edge_dict = {}
                for data in state_data:
                    key = (data['Present'], data['Next'])
                    lbl = f"{in_var}={data['Input']} / {out_var}={data['Output']}"
                    if key not in edge_dict: edge_dict[key] = []
                    edge_dict[key].append(lbl)

                vis_edges = []
                for (src, tgt), labels in edge_dict.items():
                    vis_edges.append({
                        "from": src, "to": tgt, "label": "\n".join(labels), "arrows": "to",
                        "font": {"align": "horizontal", "size": 14},
                        "smooth": {"type": "curvedCW", "roundness": 0.2} if src != tgt else {"type": "discrete"}
                    })

                html_code_state = """
                <!DOCTYPE html><html><head>
                    <script type="text/javascript" src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
                    <style type="text/css"> #mynetwork { width: 100%; height: 450px; border: 1px solid #ddd; background-color: #fafafa; border-radius: 8px; outline: none; } </style>
                </head><body>
                    <div id="mynetwork"></div>
                    <script type="text/javascript">
                        var data = { nodes: new vis.DataSet(__NODES__), edges: new vis.DataSet(__EDGES__) };
                        var network = new vis.Network(document.getElementById('mynetwork'), data, {
                            physics: { enabled: true, barnesHut: { springLength: 150, springConstant: 0.05 } },
                            edges: { color: "#7f8c8d", width: 2 }
                        });
                    </script>
                </body></html>
                """.replace("__NODES__", json.dumps(vis_nodes)).replace("__EDGES__", json.dumps(vis_edges))
                
                components.html(html_code_state, height=470)

            # =================================================================
            # TAB 4: 🌟 完美修復 D3.js 響應式波形圖 🌟
            # =================================================================
            with tab4:
                st.markdown("這是系統根據您的狀態表，**真實模擬**出的 8 個時鐘週期 (Clock Cycles) 波形：")
                st.caption("✨ **技術亮點：** 此波形圖完全由前端 D3.js 繪製，無須依賴伺服器繪圖資源，渲染極度流暢。")
                
                rules = {}
                for data in state_data:
                    rules[(data['Present'], int(data['Input']))] = (data['Next'], int(data['Output']))
                
                sim_cycles = 8 
                curr_state = state_data[0]['Present'] if state_data else "A" 
                
                x_signal, z_signal = [], []
                q_signals = {i: [] for i in range(num_vars)}
                
                prev_in = 0
                for cycle in range(sim_cycles + 1):
                    avail = [inp for (ps, inp) in rules.keys() if ps == curr_state]
                    if not avail:
                        c_in, out_v, nxt_st = (x_signal[-1] if x_signal else 0), (z_signal[-1] if z_signal else 0), curr_state
                    else:
                        if cycle == sim_cycles:
                            c_in, out_v, nxt_st = x_signal[-1], z_signal[-1], curr_state
                        else:
                            c_in = 1 - prev_in
                            if c_in not in avail: c_in = avail[0]
                            nxt_st, out_v = rules[(curr_state, c_in)]
                            prev_in = c_in
                    
                    x_signal.append(c_in)
                    z_signal.append(out_v)
                    c_bin = state_map[curr_state]
                    for i in range(num_vars): q_signals[i].append(int(c_bin[num_vars-1-i]))
                    if cycle < sim_cycles: curr_state = nxt_st

                timing_signals = []
                timing_signals.append({
                    "name": "CLK", 
                    "color": "#d35400", 
                    "data": [{"x": i/2, "y": 1 if i%2==0 else 0} for i in range(sim_cycles*2 + 1)]
                })
                timing_signals.append({
                    "name": f"Input ({in_var})", 
                    "color": "#2980b9", 
                    "data": [{"x": i, "y": x_signal[i]} for i in range(len(x_signal))]
                })
                for i in range(num_vars):
                    timing_signals.append({
                        "name": f"State (Q{i})", 
                        "color": "#c0392b", 
                        "data": [{"x": j, "y": q_signals[i][j]} for j in range(len(q_signals[i]))]
                    })
                timing_signals.append({
                    "name": f"Output ({out_var})", 
                    "color": "#27ae60", 
                    "data": [{"x": i, "y": z_signal[i]} for i in range(len(z_signal))]
                })

                timing_data = { "time_steps": sim_cycles, "signals": timing_signals }

                html_code_timing = """
                <!DOCTYPE html><html><head>
                    <script src="https://d3js.org/d3.v7.min.js"></script>
                    <style>
                        body { font-family: 'Segoe UI', Tahoma, sans-serif; margin: 0; }
                        .label { font-size: 14px; font-weight: bold; }
                        .grid-line { stroke: #ecf0f1; stroke-dasharray: 4,4; stroke-width: 1.5px; }
                        .signal-line { fill: none; stroke-width: 2.5px; }
                        .axis-text { font-size: 12px; fill: #7f8c8d; }
                    </style>
                </head><body>
                    <div id="chart"></div>
                    <script>
                        const data = __TIMING_DATA__;
                        const width = 900; 
                        const height = data.signals.length * 70 + 40;
                        const margin = {top: 30, right: 30, bottom: 30, left: 120};
                        const innerWidth = width - margin.left - margin.right;

                        const svg = d3.select("#chart").append("svg")
                            .attr("width", "100%")
                            .attr("height", height)
                            .attr("viewBox", `0 0 ${width} ${height}`);
                            
                        const g = svg.append("g").attr("transform", `translate(${margin.left}, ${margin.top})`);

                        const xScale = d3.scaleLinear().domain([0, data.time_steps]).range([0, innerWidth]);

                        const xTicks = d3.range(data.time_steps + 1);
                        g.selectAll(".grid-line").data(xTicks).enter().append("line")
                            .attr("class", "grid-line").attr("x1", d => xScale(d)).attr("x2", d => xScale(d))
                            .attr("y1", 0).attr("y2", height - margin.top - margin.bottom);

                        g.selectAll(".axis-text").data(xTicks).enter().append("text")
                            .attr("class", "axis-text").attr("x", d => xScale(d)).attr("y", height - margin.top - margin.bottom + 15)
                            .attr("text-anchor", "middle").text(d => d);

                        const lineGenerator = d3.line().x(d => xScale(d.x)).y(d => d.y === 1 ? -30 : 0).curve(d3.curveStepAfter);

                        data.signals.forEach((sig, index) => {
                            const yBase = index * 70 + 40;
                            svg.append("text").attr("x", margin.left - 15).attr("y", margin.top + yBase - 15)
                               .attr("text-anchor", "end").attr("class", "label").style("fill", sig.color).text(sig.name);
                            g.append("path").datum(sig.data).attr("class", "signal-line").attr("stroke", sig.color)
                               .attr("transform", `translate(0, ${yBase})`).attr("d", lineGenerator);
                        });
                    </script>
                </body></html>
                """.replace("__TIMING_DATA__", json.dumps(timing_data))
                
                calc_height = len(timing_signals) * 70 + 80
                components.html(html_code_timing, height=calc_height)

            # =================================================================
            # TAB 5: Verilog 程式碼
            # =================================================================
            with tab5:
                st.markdown("💡 **想要得到最詳細的邏輯閘連線圖嗎？**")
                st.markdown("業界標準的作法是將方程式轉換為 **Verilog 硬體描述語言 (HDL)**。您可以複製以下系統自動為您生成的程式碼，貼入 Quartus 或 Vivado 軟體中，即可查看完整的 RTL Viewer 邏輯閘連線圖！")
                
                v_code = f"module Sequential_Circuit(\n    input clk,\n    input {in_var},\n    output {out_var}\n);\n\n"
                for i in range(num_vars): v_code += f"    reg Q{i};\n"
                v_code += "\n"
                
                for eq_name, eq_str in eq_strings.items():
                    if eq_name == out_var: continue
                    v_str = re.sub(r"([a-zA-Z0-9_]+)'", r"~\1", eq_str).replace('·', '&').replace('+', '|')
                    v_code += f"    wire {eq_name} = {v_str};\n"
                    
                if out_var in eq_strings:
                    v_out_str = re.sub(r"([a-zA-Z0-9_]+)'", r"~\1", eq_strings[out_var]).replace('·', '&').replace('+', '|')
                    v_code += f"    assign {out_var} = {v_out_str};\n\n"
                    
                v_code += f"    always @(posedge clk) begin\n"
                for i in range(num_vars):
                    if "JK" in ff_type:
                        v_code += f"        case ({{{f'J{i}'}, {f'K{i}'}}})\n"
                        v_code += f"            2'b01: Q{i} <= 1'b0;\n            2'b10: Q{i} <= 1'b1;\n"
                        v_code += f"            2'b11: Q{i} <= ~Q{i};\n            default: Q{i} <= Q{i};\n        endcase\n"
                    elif "T" in ff_type:
                        v_code += f"        if (T{i}) Q{i} <= ~Q{i};\n"
                    elif "D" in ff_type:
                        v_code += f"        Q{i} <= D{i};\n"
                    elif "SR" in ff_type:
                        v_code += f"        case ({{{f'S{i}'}, {f'R{i}'}}})\n"
                        v_code += f"            2'b01: Q{i} <= 1'b0;\n            2'b10: Q{i} <= 1'b1;\n"
                        v_code += f"            default: Q{i} <= Q{i};\n        endcase\n"
                v_code += f"    end\nendmodule\n"
                
                st.code(v_code, language='verilog')

            # =================================================================
            # 一鍵打包匯出 (Export Report ZIP)
            # =================================================================
            st.divider()
            st.markdown("### 💾 下載期末報告")
            
            zip_buffer = io.BytesIO()
            with zipfile.ZipFile(zip_buffer, "a", zipfile.ZIP_DEFLATED, False) as zip_file:
                zip_file.writestr("1_Report.txt", report_text)
                if os.path.exists('web_circuit_diagram.png'):
                    zip_file.write('web_circuit_diagram.png', '2_Circuit_Diagram.png')
                zip_file.writestr("3_Verilog_Code.v", v_code)
            
            st.download_button(
                label="📥 一鍵下載完整專題報告 (含方程式、架構圖與 Verilog 原始碼 ZIP 檔)",
                data=zip_buffer.getvalue(),
                file_name=f"1140551_Final_Project_{ff_type}.zip",
                mime="application/zip",
                type="primary",
                use_container_width=True
            )
    else:
        st.info("👈 請在左側輸入資料，並點擊「GENERATE ALL」來生成完整系統分析。")