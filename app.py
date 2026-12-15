import streamlit as st
import pandas as pd
import numpy as np

# 1. 页面全局配置
st.set_page_config(page_title="特定细胞株 · AI配液与工艺评估工作台", page_icon="🧬", layout="wide")

st.title("🧬 特定细胞株 · AI 配液与工艺评估工作台")
st.caption("实验室上游研发闭环：锁定细胞株与工艺模式 ➔ 基础培养基与补料协同设计 ➔ 实验动力学与 AI 迭代评估")

# 2. 侧边栏：锁定【特定细胞株】与【工艺模式】边界
with st.sidebar:
    st.header("1️⃣ 锁定研发边界条件")
    cell_line = st.selectbox("选择或指定特定细胞株", [
        "HEK293F-EVs (工程化外泌体悬浮株)",
        "CHO-S (重组蛋白/抗体高表达株)",
        "原代 CAR-T / NK 免疫细胞",
        "杂交瘤细胞 (单克隆抗体株)",
        "自定义工程细胞株 (Custom)"
    ])
    if cell_line == "自定义工程细胞株 (Custom)":
        cell_line = st.text_input("输入自定义细胞株代号", value="Custom-Cell-01")

    process_mode = st.radio("确定工艺模式", [
        "Fed-batch (流加培养模式)",
        "Batch (传统批次培养)",
        "Perfusion (灌流/半连续换液)"
    ])

    vessel_vol_ml = st.number_input("当前实验体系总体积 (mL)", min_value=10.0, max_value=50000.0, value=100.0, step=10.0)
    seeding_vcd = st.number_input("初始接种密度 (×10^6 cells/mL)", min_value=0.1, max_value=5.0, value=0.5, step=0.1)

    st.divider()
    # 根据细胞株自动匹配生理特征画像
    if "HEK293" in cell_line:
        st.info("**细胞株代谢画像**：高耗糖、中等产酸；对剪切力较敏感，无血清收获期需强化抗凋亡与脂质支持。")
    elif "CHO" in cell_line:
        st.info("**细胞株代谢画像**：高密度耐受强（可达 15~25×10⁶/mL）；后期易积累乳酸与氨，补料需严格控制渗透压增量。")
    elif "CAR-T" in cell_line:
        st.info("**细胞株代谢画像**：极度依赖细胞因子信号与谷氨酰胺/精氨酸代谢；高糖易诱发 PD-1 耗竭，需维持低渗温和环境。")
    else:
        st.info("**细胞株代谢画像**：标准哺乳动物细胞代谢特征，需平衡早期比生长速率与后期产物比生产率。")

# 3. 主界面双核心工作区：左侧【配液设计（基础+补料）】，右侧【实验结果与AI评估】
col_left, col_right = st.columns([1.05, 1.15], gap="large")

# ================= 左侧：基础培养基与补料协同配液引擎 =================
with col_left:
    st.subheader("2️⃣ 协同配液设计（基础培养基 + 补料）")
    
    tab_basal, tab_feed = st.tabs(["🧪 基础培养基 (Basal)", "💉 浓缩补料液 (Feed)"])
    
    with tab_basal:
        st.markdown("**基础培养基组分微调（支撑早期指数扩增）：**")
        b_col1, b_col2 = st.columns(2)
        with b_col1:
            basal_glucose = st.slider("基础葡萄糖浓度 (mM)", 1.0, 35.0, 15.0 if "CAR-T" in cell_line else 25.0, 0.5)
            basal_gln = st.slider("L-谷氨酰胺 / 二肽 (mM)", 0.0, 8.0, 4.0, 0.5)
            basal_hepes = st.slider("HEPES 缓冲剂 (mM)", 0.0, 30.0, 15.0, 1.0)
        with b_col2:
            basal_minus = st.multiselect("基础液缺省/去除项", [
                "去酚红 (防荧光/雌激素干扰)",
                "无动物源成分 (AOF/无血清)",
                "无钙镁离子 (防悬浮结团)",
                "低内毒素 (<0.05 EU/mL)"
            ], default=["去酚红 (防荧光/雌激素干扰)", "无动物源成分 (AOF/无血清)"])
            basal_extra = st.multiselect("基础液强化添加物", [
                "重组人胰岛素 (5 mg/L)",
                "转铁蛋白 + 亚硒酸钠 (ITS)",
                "泊洛沙姆 F-68 (防剪切力保护剂)",
                "丙酮酸钠 (1.0 mM 能量补充)"
            ], default=["泊洛沙姆 F-68 (防剪切力保护剂)"])

        # 基础液理化参数自动计算
        basal_osm = 250.0 + basal_glucose * 1.0 + basal_gln * 1.0 + basal_hepes * 1.1
        nacl_g_per_l = 0.0
        if basal_osm < 290.0:
            nacl_g_per_l = round((295.0 - basal_osm) / 34.2, 2)
            basal_osm = 295.0
            
        m1, m2 = st.columns(2)
        m1.metric("基础液目标渗透压", f"{round(basal_osm, 1)} mOsm/kg", "黄金等渗区间 (290-305)")
        m2.metric("自动平衡 NaCl 添加量", f"{nacl_g_per_l} g / L", "防低渗胀破")

    with tab_feed:
        if "Batch (传统批次" in process_mode:
            st.warning("⚠️ 当前选择的工艺模式为 **Batch（批次培养）**，全周期不进行补料。如需大幅提升产物滴度，请在左侧切换为 **Fed-batch（流加培养）**。")
            feed_ratio_pct = 0.0
            feed_days = []
            feed_conc_factor = 1
        else:
            st.markdown("**高浓缩无盐补料策略（维持高活率与高分泌）：**")
            f_col1, f_col2 = st.columns(2)
            with f_col1:
                feed_conc_factor = st.selectbox("补料液浓缩倍数", ["5× 无盐浓缩补料", "10× 高浓缩无盐补料", "20× 超浓缩添加包"], index=1)
                feed_ratio_pct = st.slider("单次流加体积比例 (% 初始体积)", 1.0, 10.0, 3.5, 0.5)
            with f_col2:
                feed_days = st.multiselect("流加补料时间点", ["Day 2", "Day 3", "Day 4", "Day 5", "Day 6", "Day 7"], default=["Day 3", "Day 5"])
                feed_additives = st.multiselect("补料专属强化因子", [
                    "高浓度支链氨基酸 (BCAA)",
                    "浓缩脂质与胆固醇微乳 (外泌体/膜合成刚需)",
                    "还原型谷胱甘肽/NAC (抗氧化防凋亡)",
                    "微量元素合剂 (Zn/Cu/Mn)"
                ], default=["浓缩脂质与胆固醇微乳 (外泌体/膜合成刚需)"])

            single_feed_ml = round(vessel_vol_ml * (feed_ratio_pct / 100.0), 2)
            total_feed_ml = round(single_feed_ml * len(feed_days), 2)
            # 估算补料带来的渗透压抬升（无盐配方控制在每1%添加抬升约 6 mOsm）
            est_end_osm = round(basal_osm + (feed_ratio_pct * len(feed_days)) * 6.5, 1)

            fm1, fm2 = st.columns(2)
            fm1.metric("单次流加补料体积", f"{single_feed_ml} mL", f"累计补料 {total_feed_ml} mL")
            fm2.metric("预估收获期终点渗透压", f"{est_end_osm} mOsm/kg", "安全上限 <380" if est_end_osm < 380 else "⚠️ 渗透压偏高警告")

    # 导出实验室配制 SOP 卡片
    if st.button("📋 生成实验室配液称量与流加 SOP 指令单", use_container_width=True):
        sop_md = f"""### 实验室配液与工艺执行 SOP
- **目标细胞株**: {cell_line} | **工艺模式**: {process_mode}
- **基础培养基 ({vessel_vol_ml} mL)**: 葡萄糖 {basal_glucose} mM, L-Gln {basal_gln} mM, HEPES {basal_hepes} mM, 平衡 NaCl {nacl_g_per_l} g/L (目标渗透压 {round(basal_osm,1)} mOsm/kg)。
- **缺省与添加**: 缺省[{', '.join(basal_minus)}] | 添加[{', '.join(basal_extra)}]
- **补料执行策略**: {feed_conc_factor}，于 {', '.join(feed_days) if feed_days else '无'} 每次流加 **{round(vessel_vol_ml * (feed_ratio_pct / 100.0), 2)} mL**。
"""
        st.success("✅ 实验室执行 SOP 已生成！")
        st.markdown(sop_md)

# ================= 右侧：实验结果回流与 AI 动力学评估诊断 =================
with col_right:
    st.subheader("3️⃣ 实验数据录入与 AI 工艺评估")
    st.caption("填入本轮摇瓶/反应器实测结果，AI 自动核算动力学参数并诊断配方瓶颈：")

    e_col1, e2_col, e3_col = st.columns(3)
    with e_col1:
        harvest_day = st.number_input("收获天数 (Days)", min_value=2, max_value=14, value=5)
        peak_vcd = st.number_input("峰值活细胞密度 (×10^6/mL)", min_value=0.5, max_value=40.0, value=6.8, step=0.2)
    with e2_col:
        harvest_via = st.number_input("收获时细胞活率 (%)", min_value=10.0, max_value=100.0, value=91.5, step=0.5)
        end_lactate = st.number_input("终点乳酸浓度 (mM)", min_value=0.0, max_value=50.0, value=14.2, step=0.5)
    with e3_col:
        end_glucose = st.number_input("终点残糖浓度 (mM)", min_value=0.0, max_value=30.0, value=3.5, step=0.5)
        product_titer = st.number_input("目标产物滴度 (相对单位/mg/L)", min_value=0.1, max_value=5000.0, value=85.0, step=5.0)

    # AI 动力学核心指标核算
    # 估算累计活细胞密度积分 IVCC (梯形法近似估算 ×10^6 cells·d/mL)
    est_ivcc = round(((seeding_vcd + peak_vcd) / 2.0) * harvest_day * (harvest_via / 100.0), 2)
    # 比生长速率 mu (h^-1)
    avg_mu = round(np.log(peak_vcd / seeding_vcd) / (harvest_day * 24.0), 4)
    # 单细胞比生产率 qp
    qp = round(product_titer / (est_ivcc + 1e-5), 2)

    # 综合工艺匹配度评分算法
    score = 60
    if harvest_via >= 90: score += 15
    elif harvest_via < 80: score -= 15
    if end_lactate < 15: score += 10
    elif end_lactate > 22: score -= 15
    if peak_vcd >= 5.0: score += 10
    if 2.0 <= end_glucose <= 8.0: score += 5
    score = max(10, min(99, score))

    st.divider()
    km1, km2, km3, km4 = st.columns(4)
    km1.metric("累计 IVCC", f"{est_ivcc}", "×10⁶ cells·d/mL")
    km2.metric("比生长速率 μ", f"{avg_mu} h⁻¹", "细胞倍增效率")
    km3.metric("单细胞比生产率 qp", f"{qp}", "单位细胞分泌力")
    km4.metric("AI 工艺匹配评分", f"{score} / 100", "优秀" if score >= 85 else "需迭代优化")

    # 绘制模拟生长与代谢趋势预览
    days_arr = list(range(harvest_day + 1))
    vcd_curve = [round(seeding_vcd + (peak_vcd - seeding_vcd) * (d / harvest_day) ** 1.2, 2) for d in days_arr]
    via_curve = [round(98.5 - (98.5 - harvest_via) * (d / harvest_day) ** 1.8, 1) for d in days_arr]
    trend_df = pd.DataFrame({"Day": [f"Day {d}" for d in days_arr], "活细胞密度(×10^6/mL)": vcd_curve, "活率(%)": via_curve}).set_index("Day")
    st.line_chart(trend_df, height=200)

    # AI 智能瓶颈诊断与下一轮配方迭代指令
    st.markdown("### 🧠 AI 实验室瓶颈诊断与下一轮迭代建议")
    diagnoses = []
    if end_lactate > 20.0:
        diagnoses.append(f"🔴 **乳酸中毒瓶颈**：终点乳酸高达 **{end_lactate} mM**（抑制细胞生长与蛋白/囊泡糖基化）。建议下一轮将基础糖浓度下调 **30%**（或部分替换为半乳糖），采用少量多次流加控糖。")
    if end_glucose < 1.5 and harvest_via < 88.0:
        diagnoses.append(f"🟠 **后期营养耗竭瓶颈**：终点残糖仅 **{end_glucose} mM** 且活率跌至 **{harvest_via}%**。建议增加 1 次补料（如在 Day {max(2, harvest_day-1)} 追加 2% 浓缩补料液）以延长高活率周期。")
    if peak_vcd < 4.0 and "Fed-batch" in process_mode:
        diagnoses.append(f"🟡 **基础液支撑力不足**：流加模式下峰值密度仅 **{peak_vcd}×10⁶/mL**。建议在基础培养基中强化 **ITS（胰岛素-转铁蛋白-亚硒酸钠）** 与 **L-谷氨酰胺（增至 6 mM）**，提升前期比生长速率 μ。")
    if harvest_via >= 90.0 and end_lactate <= 18.0 and peak_vcd >= 5.0:
        diagnoses.append(f"🟢 **黄金工艺匹配达标**：当前 **{cell_line}** 在 **{process_mode}** 下生长与代谢极度平衡（IVCC={est_ivcc}，活率 {harvest_via}%）。建议直接锁定此基础+补料配方进行 **连续 3 批平行验证**！")

    for diag in diagnoses:
        st.markdown(diag)
