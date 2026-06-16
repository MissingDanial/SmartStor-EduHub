"""6 维度评估数据库 + 1 跨学科迁移矩阵的种子数据。

每个 collection 内的条目是 Dict，包含：
  id           : 唯一 id（"dim-{seq:03d}" 或 "matrix-{seq:03d}"）
  content      : 被嵌入的文本（rubric 描述 / 案例 / 反例 / 改进建议）
  metadata     : 用于过滤的元数据

元数据字段：
  dim          : 评估维度（dim_教学目标 / dim_教学内容 / ...）
  doc_type     : rubric | example | case | counter_example | improvement
  level        : A | B | C | D   (合规等级)
  subject      : 学科 (计算机/思政/管理/...)
  model        : 教学模型 (BOPPPS/PBL/对分/...)
  bloom        : 布鲁姆层级（记忆/理解/应用/分析/评价/创造）
  source       : 数据来源知识库
"""

from __future__ import annotations

from typing import Any


# ── _gen_data 扩库追加（自动生成） ──
TEACHING_OBJECTIVE_APPENDED: list[dict[str, Any]] = [
    {
        "id": "obj-011",
        "content": "案例：南京大学《普通生物学》目标'能绘制原核生物与真核生物细胞结构对比图；能解释 CRISPR-Cas9 切割机理；能基于文献设计 1 个基因编辑实验方案'。三维目标齐备,知识层配画图、能力层配方案、素养层配科研伦理。",
        "metadata": {
            "dim": "教学目标",
            "doc_type": "case",
            "level": "A",
            "subject": "生物",
            "bloom": "应用",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "obj-012",
        "content": "反例:某《高等数学》'了解极限思想;理解导数定义;掌握积分应用'。'了解/理解/掌握'均属低阶模糊动词,无任何应用、分析、评价类高阶目标,布鲁姆层级卡在理解层。",
        "metadata": {
            "dim": "教学目标",
            "doc_type": "counter_example",
            "level": "C",
            "subject": "数学",
            "source": "诊断反例库"
        }
    },
    {
        "id": "obj-013",
        "content": "改进建议:课程目标分层写法——基础层(能复述 XX 概念)、提升层(能比较 XX 与 YY 异同)、挑战层(能基于 XX 设计 YY 方案),三层对应不同学情,便于差异化教学。",
        "metadata": {
            "dim": "教学目标",
            "doc_type": "improvement",
            "level": "B",
            "source": "改进模板库"
        }
    },
    {
        "id": "obj-014",
        "content": "案例:同济大学《结构力学》目标'能用手算法分析 3 类静定结构内力;能用 SAP2000 建立有限元模型并对比手算结果;能撰写 1 份工程伦理评估报告(限 1500 字)'。融合计算、仿真、伦理三层。",
        "metadata": {
            "dim": "教学目标",
            "doc_type": "case",
            "level": "A",
            "subject": "工程",
            "bloom": "分析",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "obj-015",
        "content": "思政元素映射表:工程伦理(可对应毕业指标点 3.1)、科学精神(对应 3.2)、家国情怀(对应 3.3)、文化自信(对应 3.4)、职业规范(对应 3.5)。每条目标至少显式标注 1 个思政对应点。",
        "metadata": {
            "dim": "教学目标",
            "doc_type": "rubric",
            "level": "A",
            "subject": "思政",
            "source": "教学目标库"
        }
    },
    {
        "id": "obj-016",
        "content": "反例:某《马克思主义基本原理》'培养学生的马克思主义世界观和方法论'。目标过于抽象宏大,无具体可测行为,无法在 1 学期内观测,思政融合沦为口号。",
        "metadata": {
            "dim": "教学目标",
            "doc_type": "counter_example",
            "level": "D",
            "subject": "思政",
            "source": "诊断反例库"
        }
    },
    {
        "id": "obj-017",
        "content": "案例:中国科学技术大学《量子力学》目标'能用狄拉克符号写出氢原子本征方程;能复现 1 个两能级 Rabi 振荡实验;能批判性评价 2024 年诺贝尔物理学奖的量子纠缠实验设计'。覆盖记忆、应用、评价三阶。",
        "metadata": {
            "dim": "教学目标",
            "doc_type": "case",
            "level": "A",
            "subject": "物理",
            "bloom": "评价",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "obj-018",
        "content": "毕业要求指标点对应矩阵示例:毕业要求 1(工程知识)拆为 1.1 建模、1.2 计算、1.3 推导;毕业要求 2(问题分析)拆为 2.1 文献调研、2.2 方案比较、2.3 方案选定。每条教学目标显式注明指标点编号。",
        "metadata": {
            "dim": "教学目标",
            "doc_type": "rubric",
            "level": "A",
            "source": "教学目标库"
        }
    },
    {
        "id": "obj-019",
        "content": "案例:北京航空航天大学《航空航天材料》目标'能识别钛合金/铝锂合金/碳纤维复合材料的微观组织;能根据工况(温度/载荷)选材;能评估国产 C919 用材的国产化率与卡脖子风险'。融入大飞机工程背景。",
        "metadata": {
            "dim": "教学目标",
            "doc_type": "case",
            "level": "A",
            "subject": "工程",
            "bloom": "评价",
            "source": "2023 教创赛案例"
        }
    },
    {
        "id": "obj-020",
        "content": "反例:某《大学英语》'提高英语听说读写能力'。'提高'不可测,听说读写四类未拆解,未对应 CEFR 等级或四级分数,学情不匹配(对艺术生和工科生同一目标)。",
        "metadata": {
            "dim": "教学目标",
            "doc_type": "counter_example",
            "level": "D",
            "subject": "文学",
            "source": "诊断反例库"
        }
    },
    {
        "id": "obj-021",
        "content": "改进建议:把'培养学生分析问题的能力'改写为'能运用 5W1H 框架拆解 1 个真实商业案例的痛点,产出 1 页问题清单'。增加可观察证据、限定范围、明确产出物。",
        "metadata": {
            "dim": "教学目标",
            "doc_type": "improvement",
            "level": "B",
            "subject": "管理",
            "source": "改进模板库"
        }
    },
    {
        "id": "obj-022",
        "content": "案例:西北工业大学《飞行器设计》目标'能完成 1 份无人机总体方案设计报告(含气动/结构/动力);能使用 XFLR5 进行翼型优化;能组队完成 1 次飞行试验并答辩'。对标工程认证毕业要求 1/2/4/11。",
        "metadata": {
            "dim": "教学目标",
            "doc_type": "case",
            "level": "A",
            "subject": "工程",
            "model": "PBL",
            "bloom": "创造",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "obj-023",
        "content": "对分课堂目标写法:讲授段目标(能复述 XX 核心概念)+ 独学段目标(能完成 1 张'亮考帮'作业)+ 讨论段目标(能就 XX 议题表达 2 个观点)。三段对应不同学习活动。",
        "metadata": {
            "dim": "教学目标",
            "doc_type": "rubric",
            "level": "A",
            "model": "对分课堂",
            "source": "教学方法库"
        }
    },
    {
        "id": "obj-024",
        "content": "案例:华中科技大学《新闻采访与写作》目标'能在 1 小时内完成 1 次深度采访;能用 5W 倒金字塔结构撰写 800 字消息;能基于《新闻伦理规范》评审 1 篇争议报道'。对接业界真实工作流。",
        "metadata": {
            "dim": "教学目标",
            "doc_type": "case",
            "level": "A",
            "subject": "文学",
            "model": "BOPPPS",
            "bloom": "创造",
            "source": "2023 教创赛案例"
        }
    },
    {
        "id": "obj-025",
        "content": "反例:某《管理学原理》'理解管理的四大职能'。'理解'不可测;四大职能(计划/组织/领导/控制)未配可观察行为;与 MBA 培养目标脱节,无法支撑后续案例分析课。",
        "metadata": {
            "dim": "教学目标",
            "doc_type": "counter_example",
            "level": "C",
            "subject": "管理",
            "source": "诊断反例库"
        }
    },
    {
        "id": "obj-026",
        "content": "5E 模型目标链:参与(能提出 1 个假设)→探究(能设计 1 套验证方案)→解释(能用数据支撑结论)→拓展(能将结论迁移到新情境)→评价(能反思方法局限)。五个 E 对应五阶可测目标。",
        "metadata": {
            "dim": "教学目标",
            "doc_type": "rubric",
            "level": "A",
            "model": "5E",
            "bloom": "分析",
            "source": "教学模型库"
        }
    },
    {
        "id": "obj-027",
        "content": "案例:武汉大学《细胞生物学》目标'能区分有丝分裂与减数分裂的 5 个关键差异;能解释 P53 基因突变与肿瘤发生的分子机制;能基于 TCGA 数据库分析 1 个癌种基因表达谱'。融入真实科研数据库。",
        "metadata": {
            "dim": "教学目标",
            "doc_type": "case",
            "level": "A",
            "subject": "生物",
            "bloom": "应用",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "obj-028",
        "content": "改进建议:目标动词三禁——禁'了解/掌握/熟悉'、禁'提高/增强/培养'、禁'通过学习使学生……'。推荐使用'能+动词+对象+条件+标准'五要素句式。",
        "metadata": {
            "dim": "教学目标",
            "doc_type": "improvement",
            "level": "A",
            "source": "改进模板库"
        }
    },
    {
        "id": "obj-029",
        "content": "案例:北京师范大学《发展心理学》目标'能解释皮亚杰 4 个认知发展阶段核心特征;能设计 1 份针对 6 岁儿童的具体运算阶段观察提纲;能评述 1 篇 2023+ 期刊发表的儿童执行功能研究'。覆盖记忆/应用/评价三层。",
        "metadata": {
            "dim": "教学目标",
            "doc_type": "case",
            "level": "A",
            "subject": "心理",
            "model": "BOPPPS",
            "bloom": "评价",
            "source": "2023 教创赛案例"
        }
    },
    {
        "id": "obj-030",
        "content": "B 级目标诊断表:①动词是否含'了解/掌握'(是→扣 1 档);②是否含具体条件(否→扣 1 档);③是否对应指标点(否→扣 1 档);④学情匹配度(差→扣 1 档);⑤可评价证据(缺→扣 1 档)。5 项扣完降到 D 级。",
        "metadata": {
            "dim": "教学目标",
            "doc_type": "rubric",
            "level": "B",
            "source": "教学目标库"
        }
    },
    {
        "id": "obj-031",
        "content": "案例:中国人民大学《法理学》目标'能区分实证法学派与自然法学派的核心主张;能基于《民法典》第 142 条评析 1 个司法案例;能撰写 1 份 1500 字的法学方法论读书报告'。对标法学专业认证标准。",
        "metadata": {
            "dim": "教学目标",
            "doc_type": "case",
            "level": "A",
            "subject": "法律",
            "bloom": "评价",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "obj-032",
        "content": "改进建议:目标-内容-评价-活动四链对齐表——每条目标对应 1-2 个内容点、1 个评价任务、1 种教学活动。任何一链出现孤链即视为教学设计不完备,需补全。",
        "metadata": {
            "dim": "教学目标",
            "doc_type": "improvement",
            "level": "A",
            "source": "改进模板库"
        }
    },
]
TEACHING_CONTENT_APPENDED: list[dict[str, Any]] = [
    {
        "id": "con-011",
        "content": "A 级教学内容组织原则：知识主线 + 案例支线 + 思政暗线三线并行；每章节明确给出'什么是事实 / 什么是推论 / 什么是争议'三段式区分，训练学生批判性思维。",
        "metadata": {
            "dim": "教学内容",
            "doc_type": "rubric",
            "level": "A",
            "source": "教学内容库"
        }
    },
    {
        "id": "con-012",
        "content": "B 级：知识主线清晰但案例陈旧（如仍使用 2015 年前的电商案例讲 O2O），思政元素偶有提及但未贯穿；前沿性引文占比不足 30%。",
        "metadata": {
            "dim": "教学内容",
            "doc_type": "rubric",
            "level": "B",
            "source": "教学内容库"
        }
    },
    {
        "id": "con-013",
        "content": "C 级：内容堆砌但缺少主线；案例与知识点对应关系松散；学时超载率达 30% 以上，学生无法消化。",
        "metadata": {
            "dim": "教学内容",
            "doc_type": "rubric",
            "level": "C",
            "source": "教学内容库"
        }
    },
    {
        "id": "con-014",
        "content": "案例：南京大学《软件工程》'开源代码阅读'专题——以 Apache Kafka 源码为载体，覆盖消息中间件架构、分布式一致性、代码风格三个层次，对应毕业要求指标点 2.1/3.2/4.4。",
        "metadata": {
            "dim": "教学内容",
            "doc_type": "case",
            "level": "A",
            "subject": "计算机",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "con-015",
        "content": "案例：同济大学《建筑设计》'城市更新'项目化内容——以真实上海里弄改造项目为载体，整合建筑法规、结构选型、社区访谈三大学科，前沿性引文占比 45%。",
        "metadata": {
            "dim": "教学内容",
            "doc_type": "case",
            "level": "A",
            "subject": "工程",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "con-016",
        "content": "案例：中国科学技术大学《量子力学》'量子纠缠实验'——结合 2022 年诺贝尔物理学奖内容与潘建伟团队九章二号成果，前沿性与思政元素同步融入。",
        "metadata": {
            "dim": "教学内容",
            "doc_type": "case",
            "level": "A",
            "subject": "物理",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "con-017",
        "content": "案例：华中科技大学《外科学》'腹腔镜模拟训练'内容体系——VR 模拟器+动物手术+临床观摩三阶段递进，对应住院医师规范化培训六大核心能力。",
        "metadata": {
            "dim": "教学内容",
            "doc_type": "case",
            "level": "A",
            "subject": "医学",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "con-018",
        "content": "案例：北京师范大学《教育心理学》'学习困难儿童干预'模块——含 5 个真实案例档案、3 套评估量表（Conners/WISC/学习行为观察表）和 2 套干预方案。",
        "metadata": {
            "dim": "教学内容",
            "doc_type": "case",
            "level": "A",
            "subject": "心理",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "con-019",
        "content": "案例：南开大学《政治经济学》'共同富裕'专题——以浙江'千万工程' 20 年数据为案例库，配合国家统计局公开数据，引导学生用经济学工具分析中国式现代化。",
        "metadata": {
            "dim": "教学内容",
            "doc_type": "case",
            "level": "A",
            "subject": "经济",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "con-020",
        "content": "反例：西北工业大学《材料力学》某节课内容仍以 1990 年代教材习题为主，未引入增材制造（3D 打印）、复合材料等当代工程材料，前沿性得分低于 20%。",
        "metadata": {
            "dim": "教学内容",
            "doc_type": "counter_example",
            "level": "D",
            "subject": "工程",
            "source": "诊断反例库"
        }
    },
    {
        "id": "con-021",
        "content": "反例：北京航空航天大学《自动控制原理》某节课内容严重超载——90 分钟安排 28 个公式推导+ 12 道例题 + 2 篇论文，零互动零答疑，学时超载率 145%。",
        "metadata": {
            "dim": "教学内容",
            "doc_type": "counter_example",
            "level": "D",
            "subject": "电子",
            "source": "诊断反例库"
        }
    },
    {
        "id": "con-022",
        "content": "反例：天津大学《化工原理》思政内容生硬嵌入——在精馏章节强行加入'两弹一星精神'段落 200 字，与精馏原理毫无关联，学生反馈'贴标签'。",
        "metadata": {
            "dim": "教学内容",
            "doc_type": "counter_example",
            "level": "C",
            "subject": "化学",
            "source": "诊断反例库"
        }
    },
    {
        "id": "con-023",
        "content": "反例：武汉大学《文学经典研读》内容完全依赖教师讲授，无任何学生阅读、研讨、写作环节；'内容'等于教师 PPT 转写。",
        "metadata": {
            "dim": "教学内容",
            "doc_type": "counter_example",
            "level": "D",
            "subject": "文学",
            "source": "诊断反例库"
        }
    },
    {
        "id": "con-024",
        "content": "改进建议：B 级内容升级路径：① 用近 3 年顶刊/顶会论文替换至少 30% 陈旧案例；② 显式列出'内容-目标对应矩阵'，每条目标对应 2-3 个内容点；③ 思政元素以'问题驱动'方式融入而非段落植入。",
        "metadata": {
            "dim": "教学内容",
            "doc_type": "improvement",
            "level": "B",
            "source": "改进模板库"
        }
    },
    {
        "id": "con-025",
        "content": "改进建议：C/D 级内容诊断清单：① 学时超载率 >20% 立即砍内容；② 错漏术语查 2 本以上权威教材验证；③ 无思政元素则按学科特点补 1-2 处自然融合点（如数学补'华罗庚优选法'）。",
        "metadata": {
            "dim": "教学内容",
            "doc_type": "improvement",
            "level": "B",
            "source": "改进模板库"
        }
    },
    {
        "id": "con-026",
        "content": "改进建议：跨学科融合内容设计模板——以'核心问题'为锚（如'碳中和'），从物理（能量）、化学（材料）、工程（工艺）、经济（成本）、法律（政策）5 维切入，每维配 1 个真实案例 + 1 个讨论题。",
        "metadata": {
            "dim": "教学内容",
            "doc_type": "improvement",
            "level": "B",
            "source": "改进模板库"
        }
    },
    {
        "id": "con-027",
        "content": "内容前沿性判据 B 级补充：核心概念有 2022+ 文献支撑；案例库含至少 1 个国内前沿团队成果 + 1 个国际前沿团队成果；术语与 IEEE/ACM/ACS 等学科主流标准同步。",
        "metadata": {
            "dim": "教学内容",
            "doc_type": "rubric",
            "level": "B",
            "subject": "工程",
            "source": "教学内容库"
        }
    },
    {
        "id": "con-028",
        "content": "案例：东南大学《建筑设计》'遗产保护'专题内容——以苏州平江路、明孝陵真实测绘数据为载体，融入 BIM 逆向建模、AR 实景对比、法律保护条例三个交叉模块。",
        "metadata": {
            "dim": "教学内容",
            "doc_type": "case",
            "level": "A",
            "subject": "艺术",
            "source": "2023 教创赛案例"
        }
    },
]
TEACHING_MODEL_APPENDED: list[dict[str, Any]] = [
    {
        "id": "mod-011",
        "content": "翻转课堂三阶段：课前自学(视频+测验) → 课中内化(答疑+项目+辩论) → 课后拓展(挑战题+反思日志)。课中时间至少 60% 用于高阶活动。",
        "metadata": {
            "dim": "教学模型",
            "doc_type": "rubric",
            "level": "A",
            "model": "翻转课堂",
            "source": "教学模型库"
        }
    },
    {
        "id": "mod-012",
        "content": "案例：南京大学《普通生物学》采用 BOPPPS+对分混合模型，前 30 分钟 BOPPPS 导入与前测，中间 40 分钟对分讲授与独学，后 20 分钟小组讨论与后测，学生深度学习得分提升 28%。",
        "metadata": {
            "dim": "教学模型",
            "doc_type": "case",
            "level": "A",
            "model": "BOPPPS",
            "subject": "生物",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "mod-013",
        "content": "反例：医学院《系统解剖学》96 学时全程采用 PBL 模型，但因知识点密集、记忆量大，学生在第 6 周后参与度骤降至 40% 以下，说明模型与学情严重不匹配。",
        "metadata": {
            "dim": "教学模型",
            "doc_type": "counter_example",
            "level": "C",
            "model": "PBL",
            "subject": "医学",
            "source": "诊断反例库"
        }
    },
    {
        "id": "mod-014",
        "content": "改进建议：模型选型三步走——①标注本节课布鲁姆主导层级 ②圈出内容类型(理论/实验/项目) ③按匹配表(BOPPPS/对分/PBL/5E)选 1-2 个组合，明确每个环节的时长占比。",
        "metadata": {
            "dim": "教学模型",
            "doc_type": "improvement",
            "level": "B",
            "source": "改进模板库"
        }
    },
    {
        "id": "mod-015",
        "content": "BOPPPS 选用判据：单节课时长 45-90 分钟、有明确知识点(可拆为导入-讲授-练习)、需形成性测评；不适用于纯项目式大课(>4 学时连排)。",
        "metadata": {
            "dim": "教学模型",
            "doc_type": "rubric",
            "level": "A",
            "model": "BOPPPS",
            "source": "教学模型库"
        }
    },
    {
        "id": "mod-016",
        "content": "案例：同济大学《建筑设计初步》采用 5E 模型贯穿 16 周：参与(实地踏勘) → 探究(案例测绘) → 解释(概念生成) → 拓展(多方案推敲) → 评价(公开展评)。作品集完成度 100%。",
        "metadata": {
            "dim": "教学模型",
            "doc_type": "case",
            "level": "A",
            "model": "5E",
            "subject": "艺术",
            "source": "2023 教创赛案例"
        }
    },
    {
        "id": "mod-017",
        "content": "PBL 选用判据：需 4 学时以上连续时间、有真实驱动问题、学生具备基本前置知识、配套项目评估 rubric；不适用于 90 分钟微课或纯概念教学。",
        "metadata": {
            "dim": "教学模型",
            "doc_type": "rubric",
            "level": "A",
            "model": "PBL",
            "source": "教学模型库"
        }
    },
    {
        "id": "mod-018",
        "content": "反例：思政课用 5E 模型讲中国近代史，'探究'环节无实验对象、'解释'环节史料堆砌、'评价'环节缺失，5E 流于口号——该用讲授+案例+辩论的混合模型。",
        "metadata": {
            "dim": "教学模型",
            "doc_type": "counter_example",
            "level": "D",
            "model": "5E",
            "subject": "思政",
            "source": "诊断反例库"
        }
    },
    {
        "id": "mod-019",
        "content": "案例：中国科学技术大学《量子力学》对分课堂变式——讲授 25 分钟核心定理，独学 15 分钟推演习题，讨论 25 分钟小组互讲，小结 15 分钟随堂测，覆盖记忆→理解→应用三层。",
        "metadata": {
            "dim": "教学模型",
            "doc_type": "case",
            "level": "A",
            "model": "对分课堂",
            "subject": "物理",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "mod-020",
        "content": "混合模型匹配指南：BOPPPS-PBL(前测导入+项目实施)适合 90-180 分钟工科课；对分+翻转(独学+答疑)适合理论推演类；5E+对分(探究+讲授)适合自然探究类。",
        "metadata": {
            "dim": "教学模型",
            "doc_type": "rubric",
            "level": "A",
            "source": "教学模型库"
        }
    },
    {
        "id": "mod-021",
        "content": "改进建议：BOPPPS 缺哪个环节就补哪个，最常缺的是 Pre-assessment(前测)与 Post-assessment(后测)；PBL 最常缺的是'驱动问题'的真实性与'多元评价 rubric'。",
        "metadata": {
            "dim": "教学模型",
            "doc_type": "improvement",
            "level": "B",
            "source": "改进模板库"
        }
    },
    {
        "id": "mod-022",
        "content": "案例：北京航空航天大学《航空航天材料》BOPPPS-PBL 混合——前 30 分钟 BOPPPS 完成 Bridge-in(失事案例)+Pre-assessment，后 60 分钟 PBL 团队完成'飞机蒙皮选材'驱动问题，产出技术报告。",
        "metadata": {
            "dim": "教学模型",
            "doc_type": "case",
            "level": "A",
            "model": "BOPPPS-PBL",
            "subject": "工程",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "mod-028",
        "content": "案例：华中科技大学《机械原理》5E+BOPPPS 双环模型——外环 5E(参与-探究-解释-拓展-评价)贯穿 8 周项目，内环 BOPPPS(导入-前测-参与-后测-小结)嵌入每 90 分钟课堂，实现长周期项目与短周期节奏兼顾。",
        "metadata": {
            "dim": "教学模型",
            "doc_type": "case",
            "level": "A",
            "model": "5E",
            "subject": "工程",
            "source": "2024 教创赛案例"
        }
    },
]
TEACHING_METHOD_APPENDED: list[dict[str, Any]] = [
    {
        "id": "met-011",
        "content": "案例：南京大学《软件工程》采用'翻转课堂+对分'混合方法：课前学生看 MOOC（记忆/理解层）+ 课中 30 分钟对分讨论（应用层）+ 课后 GitHub 协作项目（创造层）。互动占比 65%，方法匹配布鲁姆三阶。",
        "metadata": {
            "dim": "教学方法",
            "doc_type": "case",
            "level": "A",
            "subject": "计算机",
            "model": "翻转课堂",
            "bloom": "应用",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "met-012",
        "content": "案例：同济大学《建筑构造》采用'实地踏勘+工作室项目'方法：先组织学生实地考察 3 处历史保护建筑，再用 CAD+SketchUp 完成 1:50 节点详图设计，培养工程伦理与工匠精神。",
        "metadata": {
            "dim": "教学方法",
            "doc_type": "case",
            "level": "A",
            "subject": "工程",
            "bloom": "创造",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "met-013",
        "content": "案例：中国科学技术大学《量子力学》用'概念地图+苏格拉底式提问'方法：要求学生用思维导图梳理 Hilbert 空间、算符本征态关系，教师通过 8 轮追问暴露认知盲区，对应分析/评价层。",
        "metadata": {
            "dim": "教学方法",
            "doc_type": "case",
            "level": "A",
            "subject": "物理",
            "model": "BOPPPS",
            "bloom": "分析",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "met-014",
        "content": "案例：北京航空航天大学《飞行动力学》采用'高保真仿真+反例对比'方法：先用 FlightGear 仿真验证理论解，再用 NTSB 真实事故案例做反例对比讨论，培养工程系统思维与安全伦理。",
        "metadata": {
            "dim": "教学方法",
            "doc_type": "case",
            "level": "A",
            "subject": "工程",
            "bloom": "评价",
            "source": "2023 教创赛案例"
        }
    },
    {
        "id": "met-015",
        "content": "案例：西北工业大学《航空材料》用'项目式+角色扮演'方法：4 人小组分别扮演材料工程师、测试工程师、适航审查员、客户代表，围绕 Ti-6Al-4V 选材开展 4 轮决策辩论，覆盖应用-评价双层。",
        "metadata": {
            "dim": "教学方法",
            "doc_type": "case",
            "level": "A",
            "subject": "工程",
            "model": "PBL",
            "bloom": "评价",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "met-016",
        "content": "案例：华中科技大学《临床技能学》采用'SimMan 模拟人+标准化病人'双轨方法：先在模拟人上反复演练心肺复苏（应用层），再与标准化病人完成病史采集与沟通（创造层），互动达 80%。",
        "metadata": {
            "dim": "教学方法",
            "doc_type": "case",
            "level": "A",
            "subject": "医学",
            "bloom": "创造",
            "source": "2023 教创赛案例"
        }
    },
    {
        "id": "met-017",
        "content": "案例：武汉大学《知识产权法》采用'裁判文书研习+模拟法庭'方法：精读 5 份最高法典型案例，再分组扮演原告/被告/法官完成 90 分钟庭审辩论，对应布鲁姆应用-评价-创造三阶。",
        "metadata": {
            "dim": "教学方法",
            "doc_type": "case",
            "level": "A",
            "subject": "法律",
            "bloom": "创造",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "met-018",
        "content": "案例：北京师范大学《发展心理学》用'同伴教学+学习日志'方法：学生两两配对轮流讲授皮亚杰认知发展阶段理论（记忆层），同时撰写反思日志关联自身成长经历（理解层）。",
        "metadata": {
            "dim": "教学方法",
            "doc_type": "case",
            "level": "A",
            "subject": "心理",
            "bloom": "理解",
            "source": "2023 教创赛案例"
        }
    },
    {
        "id": "met-019",
        "content": "案例：中国人民大学《计量经济学》采用'数据复现+Stata 实操'方法：学生用 CHFS 中国家庭金融调查数据复现一篇 AER 论文结果，过程穿插 5 段教师演示与 3 轮小组互评。",
        "metadata": {
            "dim": "教学方法",
            "doc_type": "case",
            "level": "A",
            "subject": "经济",
            "bloom": "应用",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "met-020",
        "content": "案例：南开大学《有机化学》采用'微实验+绿色化学'方法：所有反应在 1.5 mL 离心管中完成（10-100 倍减量），引导学生对比传统工艺的 E-factor 与废物处理成本，融入可持续发展思政。",
        "metadata": {
            "dim": "教学方法",
            "doc_type": "case",
            "level": "A",
            "subject": "化学",
            "bloom": "应用",
            "source": "2023 教创赛案例"
        }
    },
    {
        "id": "met-021",
        "content": "反例：某高校《马克思主义基本原理》90 分钟全程播放慕课视频，无提问、无讨论、无作业——'信息化教学'沦为单向上传。学生反馈注意力下降至 20% 以下，思政目标彻底落空。",
        "metadata": {
            "dim": "教学方法",
            "doc_type": "counter_example",
            "level": "D",
            "subject": "思政",
            "source": "诊断反例库"
        }
    },
    {
        "id": "met-022",
        "content": "反例：天津大学《流体力学》实验课把'演示实验'当'学生实验'——教师操作全班观看，30 名学生零操作、零数据、零报告。互动 0%，高阶目标完全未落实。",
        "metadata": {
            "dim": "教学方法",
            "doc_type": "counter_example",
            "level": "D",
            "subject": "工程",
            "source": "诊断反例库"
        }
    },
    {
        "id": "met-023",
        "content": "反例：东南大学《自动控制原理》90 分钟用 BOPPPS 但 Participatory 环节仅做 1 道选择题（占 2 分钟），其余 88 分钟仍为纯讲授——形式套用而无方法实质。",
        "metadata": {
            "dim": "教学方法",
            "doc_type": "counter_example",
            "level": "C",
            "subject": "电子",
            "model": "BOPPPS",
            "source": "诊断反例库"
        }
    },
    {
        "id": "met-024",
        "content": "反例：北京理工大学《工程力学》期末采用'开卷考试 100%'，无平时过程性任务；学生考前突击抄公式，3 周后遗忘率超 70%。评价方式与教学方法严重脱节。",
        "metadata": {
            "dim": "教学方法",
            "doc_type": "counter_example",
            "level": "D",
            "subject": "工程",
            "source": "诊断反例库"
        }
    },
    {
        "id": "met-025",
        "content": "改进建议：哈尔滨工业大学《机械原理》将'讲授 60 分钟+演示 20 分钟'重组为'翻转视频 15 分钟+拆装实操 50 分钟+小组互评 15 分钟+教师精讲 10 分钟'，互动由 22% 提升至 78%。",
        "metadata": {
            "dim": "教学方法",
            "doc_type": "improvement",
            "level": "B",
            "subject": "工程",
            "model": "翻转课堂",
            "source": "改进模板库"
        }
    },
    {
        "id": "met-026",
        "content": "改进建议：复旦大学《国际关系》原为纯讲授，可补 3 个方法：①课前 5 分钟时事新闻复盘（记忆层）②中段 20 分钟小組辩论（评价层）③课后 1 页政策备忘录（创造层）。",
        "metadata": {
            "dim": "教学方法",
            "doc_type": "improvement",
            "level": "B",
            "subject": "历史",
            "source": "改进模板库"
        }
    },
    {
        "id": "met-027",
        "content": "改进建议：上海交通大学《生物统计学》把单一计算练习升级为'临床真实数据集+团队分析+海报展示+同行评议'四步法，每步对应布鲁姆应用-分析-创造-评价四阶，互动时长 ≥50%。",
        "metadata": {
            "dim": "教学方法",
            "doc_type": "improvement",
            "level": "B",
            "subject": "生物",
            "model": "PBL",
            "source": "改进模板库"
        }
    },
    {
        "id": "met-028",
        "content": "改进建议：厦门大学《海洋生态学》原 4 学时连排讲授，改为'5E 探究链'：Engage（潮间带短视频导入 10 分钟）→ Explore（采样方案设计 30 分钟）→ Explain（教师讲授 30 分钟）→ Elaborate（群落数据分析 50 分钟）→ Evaluate（海报答辩 40 分钟），互动率由 18% 提至 72%。",
        "metadata": {
            "dim": "教学方法",
            "doc_type": "improvement",
            "level": "B",
            "subject": "生物",
            "model": "5E",
            "source": "改进模板库"
        }
    },
]
TEACHING_ORGANIZATION_APPENDED: list[dict[str, Any]] = [
    {
        "id": "org-011",
        "content": "案例：南京大学《软件工程》BOPPPS+对分课堂混编组织：导入(5min 案例：Tesla OTA 召回)→目标陈述(5min)→前测(雨课堂 5 题 10min)→讲授(35min 含 UML 时序图)→对分独学(15min 写缺陷报告)→小组对话(15min)→后测+小结(5min)，全程显式过渡。",
        "metadata": {
            "dim": "教学组织",
            "doc_type": "case",
            "level": "A",
            "subject": "计算机",
            "model": "BOPPPS",
            "bloom": "应用",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "org-012",
        "content": "案例：同济大学《建筑构造》翻转课堂三段式：课前学生看 15 分钟 MOOC+完成 5 题诊断；课中 80 分钟分 4 站轮转(节点构造、防水层、保温层、装配式)；课后 30 分钟完成 1 个真实节点剖面图。三阶段用 QR 码做物理动线引导。",
        "metadata": {
            "dim": "教学组织",
            "doc_type": "case",
            "level": "A",
            "subject": "工程",
            "model": "翻转课堂",
            "bloom": "创造",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "org-013",
        "content": "反例：某《线性代数》课 4 学时连排，老师全程板书推矩阵秩，中间 0 互动、0 提问、0 休息——学生注意力曲线在第 25 分钟就开始崩溃，但教师未察觉。",
        "metadata": {
            "dim": "教学组织",
            "doc_type": "counter_example",
            "level": "D",
            "subject": "数学",
            "source": "诊断反例库"
        }
    },
    {
        "id": "org-014",
        "content": "改进建议：在 90 分钟课堂中插入 3 次'注意力重启'——第 20 分钟用 1 道 Kahoot 抢答题，第 45 分钟用 2 分钟小组讨论，第 70 分钟用 1 个真实案例视频片段。每次 ≤3 分钟。",
        "metadata": {
            "dim": "教学组织",
            "doc_type": "improvement",
            "level": "B",
            "source": "改进模板库"
        }
    },
    {
        "id": "org-015",
        "content": "时间分配黄金比例：导入 10% / 讲授 30% / 互动 40% / 小结 10% / 缓冲 10%。超过 50% 讲授视为'教师独白型'组织，C 级以下。",
        "metadata": {
            "dim": "教学组织",
            "doc_type": "rubric",
            "level": "A",
            "source": "教学组织库"
        }
    },
    {
        "id": "org-016",
        "content": "案例：中国科大《量子力学》5E 探究组织：Engage(费曼路径积分视频 5min)→Explore(2 人组用 QuTiP 模拟布洛赫球 20min)→Explain(对比经典/量子轨迹 25min)→Elaborate(扩展到超冷原子实验 25min)→Evaluate(同组互评报告 15min)。",
        "metadata": {
            "dim": "教学组织",
            "doc_type": "case",
            "level": "A",
            "subject": "物理",
            "model": "5E",
            "bloom": "分析",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "org-017",
        "content": "案例：北航《飞行动力学》BOPPPS-PBL 混合：前 30 分钟 BOPPPS 完成导入(近 5 年空难案例)→目标→前测(10 题飞行包线)；后 60 分钟 PBL 完成小组爬升/下降剖面设计并用 X-Plane 仿真验证，教师引导不主导。",
        "metadata": {
            "dim": "教学组织",
            "doc_type": "case",
            "level": "A",
            "subject": "工程",
            "model": "BOPPPS-PBL",
            "bloom": "创造",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "org-018",
        "content": "反例：某思政课 4 学时连排纯念 PPT，无视频、无提问、无小组、无案例，学生低头玩手机达 70%，教师无任何干预。组织彻底失败。",
        "metadata": {
            "dim": "教学组织",
            "doc_type": "counter_example",
            "level": "D",
            "subject": "思政",
            "source": "诊断反例库"
        }
    },
    {
        "id": "org-019",
        "content": "案例：华中科大《临床诊断学》SP(标准化病人)三站式：第 1 站 SP 接诊 15min+教师远程评分；第 2 站 影像读片 15min+AI 辅助；第 3 站 病例讨论 15min+OSCE 量规。每站间有 3 分钟转场与反馈。",
        "metadata": {
            "dim": "教学组织",
            "doc_type": "case",
            "level": "A",
            "subject": "医学",
            "model": "PBL",
            "bloom": "应用",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "org-020",
        "content": "案例：武汉大学《经济学原理》对分课堂 3 阶段组织：精讲(25min 讲机会成本)→独学(20min 完成'自己 1 周时间分配表')→对话(35min 4 人组对比分配差异+全班抽样分享)。独学段全程静音+专注。",
        "metadata": {
            "dim": "教学组织",
            "doc_type": "case",
            "level": "A",
            "subject": "经济",
            "model": "对分课堂",
            "bloom": "应用",
            "source": "2023 教创赛案例"
        }
    },
    {
        "id": "org-021",
        "content": "改进建议：把 90 分钟课拆成 3 个 25-30 分钟子模块，每个子模块用不同方法(讲授/案例/项目)；中间过渡 2 分钟用 1 个'上节回顾'问题。结构化模板可复制。",
        "metadata": {
            "dim": "教学组织",
            "doc_type": "improvement",
            "level": "B",
            "source": "改进模板库"
        }
    },
    {
        "id": "org-022",
        "content": "应急预案—实验课专项：化学灼伤(流水冲洗 15min+送校医)；生物感染(75% 乙醇+上报)；电器短路(切断电源+用 CO2 灭火器)；辐射源(退至屏蔽区+通知放射管理员)。每条预案贴实验台显眼位置。",
        "metadata": {
            "dim": "教学组织",
            "doc_type": "rubric",
            "level": "A",
            "subject": "化学",
            "source": "教学组织库"
        }
    },
    {
        "id": "org-023",
        "content": "案例：北师大《发展心理学》对分+PBL 混合：30 分钟讲授皮亚杰认知发展阶段；30 分钟学生写'我 3-6 岁记忆片段'独学；30 分钟 5 人组完成'案例儿童行为分析'PBL 项目。三段用 PPT 翻页卡做物理时间提示。",
        "metadata": {
            "dim": "教学组织",
            "doc_type": "case",
            "level": "A",
            "subject": "心理",
            "model": "对分课堂",
            "bloom": "分析",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "org-024",
        "content": "反例：90 分钟实验课 60 分钟讲理论、20 分钟做实验、10 分钟写报告——主次颠倒。学生来不及消化理论就上手，结果实验失败率 60%。组织严重失衡。",
        "metadata": {
            "dim": "教学组织",
            "doc_type": "counter_example",
            "level": "C",
            "subject": "生物",
            "source": "诊断反例库"
        }
    },
    {
        "id": "org-025",
        "content": "B 级：环节基本衔接但时长偏差 20-30%；缺 1 项应急预案(如学生迟到/设备故障未考虑)；过渡语句表述口语化未精炼。",
        "metadata": {
            "dim": "教学组织",
            "doc_type": "rubric",
            "level": "B",
            "source": "教学组织库"
        }
    },
    {
        "id": "org-026",
        "content": "案例：南开大学《有机化学》对分+翻转混合：课前 15 分钟 MOOC(亲核取代机理)；课中 75 分钟分讲授(20min)+独学(15min 画反应能垒图)+对话(20min 机理对比)+随堂测(20min)；课后 30 分钟完成真题。",
        "metadata": {
            "dim": "教学组织",
            "doc_type": "case",
            "level": "A",
            "subject": "化学",
            "model": "翻转课堂",
            "bloom": "理解",
            "source": "2023 教创赛案例"
        }
    },
    {
        "id": "org-027",
        "content": "改进建议：每个环节开头加 1 句'上节回顾'，结尾加 1 句'下节预告'；制作 1 张时间分配甘特图(可视化各环节时长)；准备 3 套备用时长方案(正常/超时 20%/超时 50%)。",
        "metadata": {
            "dim": "教学组织",
            "doc_type": "improvement",
            "level": "B",
            "source": "改进模板库"
        }
    },
    {
        "id": "org-028",
        "content": "案例：哈尔滨工业大学《机械原理》BOPPPS-PBL：导入(机械手表视频 5min)→目标陈述(能设计 1 个连杆机构)→前测(线上 5 题 10min)→PBL 小组完成连杆机构 SolidWorks 建模与运动仿真(60min)→后测(每个组 3min 答辩)→小结(5min 教师总结+评分)。",
        "metadata": {
            "dim": "教学组织",
            "doc_type": "case",
            "level": "A",
            "subject": "工程",
            "model": "BOPPPS-PBL",
            "bloom": "创造",
            "source": "2024 教创赛案例"
        }
    },
]
TEACHING_ASSESSMENT_APPENDED: list[dict[str, Any]] = [
    {
        "id": "asm-011",
        "content": "案例：南京大学《软件工程》课程采用过程性档案袋评价——Git 提交记录 20%、结对编程互评 20%、需求文档 20%、里程碑答辩 25%、期末复盘 15%，覆盖布鲁姆应用至创造五层。",
        "metadata": {
            "dim": "教学评价",
            "doc_type": "case",
            "level": "A",
            "subject": "计算机",
            "model": "PBL",
            "bloom": "创造",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "asm-012",
        "content": "案例：同济大学《建筑设计》采用双盲互评——学生作品先经 3 名同班互评打分（占 40%），再由教师集中评议（占 50%），自评 10%，量规按空间/结构/美学三维各 5 档。",
        "metadata": {
            "dim": "教学评价",
            "doc_type": "case",
            "level": "A",
            "subject": "艺术",
            "bloom": "评价",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "asm-013",
        "content": "案例：中国科大《量子力学》引入 SOLE 自组织学习环境评价——课前学习日志 25%、同伴教学视频 25%、MOOC 测验 20%、期末口试 30%，突出理解与分析层级。",
        "metadata": {
            "dim": "教学评价",
            "doc_type": "case",
            "level": "A",
            "subject": "物理",
            "model": "翻转课堂",
            "bloom": "分析",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "asm-014",
        "content": "反例：某高校《马克思主义基本原理》课评价方案为'期末闭卷 100%'，无平时表现、无思政实践、无过程性证据，无法对应价值塑造目标，评价失真。",
        "metadata": {
            "dim": "教学评价",
            "doc_type": "counter_example",
            "level": "D",
            "subject": "思政",
            "source": "诊断反例库"
        }
    },
    {
        "id": "asm-015",
        "content": "反例：医学《病理学》课程形成性评价仅有'出勤签到 10%'，未涉及切片判读、案例分析、临床推理等高阶任务，评价维度单一。",
        "metadata": {
            "dim": "教学评价",
            "doc_type": "counter_example",
            "level": "C",
            "subject": "医学",
            "source": "诊断反例库"
        }
    },
    {
        "id": "asm-016",
        "content": "Rubric 4 维设计：知识(30%) + 能力(40%) + 素养(20%) + 创新(10%)。每维 5 档：卓越(90+)/熟练(80-89)/达成(70-79)/发展中(60-69)/未达成(<60)，并附 3 条可观察行为锚点。",
        "metadata": {
            "dim": "教学评价",
            "doc_type": "rubric",
            "level": "A",
            "source": "教学评价库"
        }
    },
    {
        "id": "asm-017",
        "content": "增值评价方法：基线测评(0 周) → 过程性 3 次测评 → 终结性测评(末周)。增值分 = 终结分 - 基线分，剔除起点差异，更公平反映教学增量。",
        "metadata": {
            "dim": "教学评价",
            "doc_type": "rubric",
            "level": "A",
            "source": "教学评价库"
        }
    },
    {
        "id": "asm-018",
        "content": "案例：北航《航空航天材料》课程采用 OBE 成果导向评价——以毕业要求指标点 1.3/2.2/3.1 为锚定，每项任务标注对应指标点，期末计算达成度 = 实际得分/目标分。",
        "metadata": {
            "dim": "教学评价",
            "doc_type": "case",
            "level": "A",
            "subject": "工程",
            "bloom": "应用",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "asm-019",
        "content": "案例：西工大《飞行器设计》采用分层评价——基础层(60%：气动/结构/推进) + 综合层(30%：总体方案) + 创新层(10%：颠覆性创意)，对应布鲁姆应用-分析-创造三阶。",
        "metadata": {
            "dim": "教学评价",
            "doc_type": "case",
            "level": "A",
            "subject": "工程",
            "bloom": "创造",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "asm-020",
        "content": "案例：华中科大《工程伦理》采用案例辩论式评价——撰写 1 篇 2000 字案例分析(40%) + 5 人辩论赛(30%) + 反思日志 10 篇(20%) + 同行互评(10%)，融合思政与评价素养。",
        "metadata": {
            "dim": "教学评价",
            "doc_type": "case",
            "level": "A",
            "subject": "思政",
            "model": "PBL",
            "bloom": "评价",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "asm-021",
        "content": "反例：某工科《数据结构》期末机考 100%，无阶段性 OJ 提交、无算法设计报告、无团队项目，仅能考核记忆/理解，无法测算法设计与系统创造能力。",
        "metadata": {
            "dim": "教学评价",
            "doc_type": "counter_example",
            "level": "D",
            "subject": "计算机",
            "source": "诊断反例库"
        }
    },
    {
        "id": "asm-022",
        "content": "对分课堂评价三段：讲授段(客观题随堂测 10%)、内化段(独学笔记 20%)、讨论段(亮考帮贡献度 20%) + 期末综合(50%)。兼顾过程与结果。",
        "metadata": {
            "dim": "教学评价",
            "doc_type": "rubric",
            "level": "B",
            "model": "对分课堂",
            "source": "教学评价库"
        }
    },
    {
        "id": "asm-023",
        "content": "改进建议：增设 1 次阶段性项目答辩(20%)；量规 4 档改为 5 档并附行为锚点；自评/互评占比提升至 15%；建立评价-目标对应矩阵 100% 覆盖。",
        "metadata": {
            "dim": "教学评价",
            "doc_type": "improvement",
            "level": "B",
            "source": "改进模板库"
        }
    },
    {
        "id": "asm-024",
        "content": "案例：武大《心理健康教育》课采用过程性档案袋——课堂参与(20%)、案例分析报告 5 篇(30%)、团体辅导方案设计(30%)、自我成长反思(20%)，突出应用与创造层级。",
        "metadata": {
            "dim": "教学评价",
            "doc_type": "case",
            "level": "A",
            "subject": "心理",
            "bloom": "创造",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "asm-025",
        "content": "案例：北师大《教育研究方法》采用三角互证评价——量化研究设计(30%) + 田野调查质性分析(30%) + 混合方法报告(30%) + 学术伦理审查(10%)，覆盖方法-分析-评价全层。",
        "metadata": {
            "dim": "教学评价",
            "doc_type": "case",
            "level": "A",
            "subject": "教育",
            "model": "PBL",
            "bloom": "评价",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "asm-026",
        "content": "案例：人大《经济学原理》采用数据驱动评价——课前预习题(10%)、计量软件上机报告(25%)、真实经济数据分析(25%)、政策建议答辩(30%)、反思总结(10%)，突出高阶分析。",
        "metadata": {
            "dim": "教学评价",
            "doc_type": "case",
            "level": "A",
            "subject": "经济",
            "bloom": "分析",
            "source": "2024 教创赛案例"
        }
    },
    {
        "id": "asm-027",
        "content": "5E 教学模型评价五环：参与(Engage 提问互动 10%) + 探究(Explore 实验记录 25%) + 解释(Explain 概念图 25%) + 拓展(Elaborate 迁移应用 25%) + 评价(Evaluate 多元证据 15%)。",
        "metadata": {
            "dim": "教学评价",
            "doc_type": "rubric",
            "level": "A",
            "model": "5E",
            "subject": "生物",
            "source": "教学模型库"
        }
    },
    {
        "id": "asm-028",
        "content": "改进建议：增加 1 次同伴互评(15%)，量规增加'创新性'维度(10%)，评价反馈时效 ≤3 天；建立'评价-学习改进'闭环，每次评价附 1 份'下一步行动建议'。",
        "metadata": {
            "dim": "教学评价",
            "doc_type": "improvement",
            "level": "B",
            "source": "改进模板库"
        }
    },
]
CROSS_SUBJECT_MATRIX_APPENDED: list[dict[str, Any]] = [
    {
        "id": "mat-009",
        "content": "计算机→电子 迁移权重 0.88：嵌入式系统、FPGA 开发、数字信号处理中算法与硬件协同设计高度共通；同济《嵌入式系统设计》PBL 案例可双向迁移。",
        "metadata": {
            "from": "计算机",
            "to": "电子",
            "weight": 0.88,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-010",
        "content": "思政→历史 迁移权重 0.92：两学科共享史料实证、价值判断与家国情怀叙事；案例教学法与口述史方法可无缝迁移，南大《中国近现代史纲要》混合式案例可借鉴。",
        "metadata": {
            "from": "思政",
            "to": "历史",
            "weight": 0.92,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-011",
        "content": "医学→生物 迁移权重 0.85：分子生物学、病理学、遗传学机理相通；实验技能（PCR/电泳/细胞培养）几乎完全通用；中科大《生命科学前沿》PBL 跨学科案例可迁移。",
        "metadata": {
            "from": "医学",
            "to": "生物",
            "weight": 0.85,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-012",
        "content": "心理学→教育学 迁移权重 0.87：认知发展、学习理论、动机激励等核心理论直接迁移；北师大《发展与教育心理学》BOPPPS 案例可平移至学科教学法课程。",
        "metadata": {
            "from": "心理",
            "to": "教育",
            "weight": 0.87,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-013",
        "content": "工程→管理 迁移权重 0.75：项目管理、供应链优化、质量管理（六西格玛）跨域通用；西工大《工业工程》PBL 案例可迁移至 MBA 运营管理课程。",
        "metadata": {
            "from": "工程",
            "to": "管理",
            "weight": 0.75,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-014",
        "content": "经济→法律 迁移权重 0.78：法经济学、反垄断法、知识产权法、合同法等领域深度交叉；案例分析、判例研习方法完全通用；人大《经济法》对分课堂可借鉴。",
        "metadata": {
            "from": "经济",
            "to": "法律",
            "weight": 0.78,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-015",
        "content": "化学→医学 迁移权重 0.72：药理化学、临床化学、毒理学共享分子机理；实验方法（光谱/色谱/质谱）通用；案例：药学院《药物化学》PBL 借鉴化学系分子设计。",
        "metadata": {
            "from": "化学",
            "to": "医学",
            "weight": 0.72,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-016",
        "content": "文学→艺术 迁移权重 0.83：叙事结构、象征手法、审美批评理论深度相通；剧本创作、影视文学案例可双向迁移；南大文学院与艺术学院联合 PBL 课程可参考。",
        "metadata": {
            "from": "文学",
            "to": "艺术",
            "weight": 0.83,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-017",
        "content": "数学→计算机 迁移权重 0.93：离散数学、线性代数、概率论是算法与机器学习的基石；抽象建模能力完全通用；哈工大《计算数学》对分课堂可平移。",
        "metadata": {
            "from": "数学",
            "to": "计算机",
            "weight": 0.93,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-018",
        "content": "物理→电子 迁移权重 0.9：电磁学、量子力学、半导体物理直接支撑电子器件原理；实验技能（示波器/频谱分析）通用；东南大学《电子电路》PBL 案例可迁移。",
        "metadata": {
            "from": "物理",
            "to": "电子",
            "weight": 0.9,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-019",
        "content": "生物→化学 迁移权重 0.7：化学生物学、酶催化机理、代谢通路共享；天大《化学生物学》交叉课程同时调用两套知识体系，迁移案例丰富。",
        "metadata": {
            "from": "生物",
            "to": "化学",
            "weight": 0.7,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-020",
        "content": "管理→经济 迁移权重 0.82：企业战略、市场分析、博弈论、组织经济学高度融合；案例：MBA 战略管理课与产业经济学课的 PBL 案例可共用。",
        "metadata": {
            "from": "管理",
            "to": "经济",
            "weight": 0.82,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-021",
        "content": "教育→心理 迁移权重 0.88：教育心理学、学习科学、发展心理学互相支撑；教学实验设计、问卷调研方法通用；武大《教育心理学》BOPPPS 模板可借鉴。",
        "metadata": {
            "from": "教育",
            "to": "心理",
            "weight": 0.88,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-022",
        "content": "法律→管理 迁移权重 0.68：公司法、合同法、劳动法等商法领域与企业经营管理深度交叉；案例教学、模拟法庭方法可平移至企业合规管理课程。",
        "metadata": {
            "from": "法律",
            "to": "管理",
            "weight": 0.68,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-023",
        "content": "艺术→心理 迁移权重 0.65：艺术治疗、审美心理学、创造力心理学是新兴交叉；案例分析法与质性研究方法通用；但艺术创作主观性与心理实验方法差异大。",
        "metadata": {
            "from": "艺术",
            "to": "心理",
            "weight": 0.65,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-024",
        "content": "创新→工程 迁移权重 0.8：双钻模型、设计思维、精益创业方法在工程创新项目中深度应用；北航《工程创新设计》PBL 案例可迁移至创业管理课程。",
        "metadata": {
            "from": "创新",
            "to": "工程",
            "weight": 0.8,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-025",
        "content": "创新→管理 迁移权重 0.78：商业模式画布、精益创业、敏捷开发在创业管理中广泛应用；案例：清华 x-lab 与经管学院联合课程的双向迁移价值高。",
        "metadata": {
            "from": "创新",
            "to": "管理",
            "weight": 0.78,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-026",
        "content": "数学→经济 迁移权重 0.86：微观经济学、计量经济学、博弈论高度数学化；建模能力完全通用；南开《计量经济学》对分课堂案例可迁移至数学建模课。",
        "metadata": {
            "from": "数学",
            "to": "经济",
            "weight": 0.86,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-027",
        "content": "计算机→数学 迁移权重 0.8：数值计算、符号计算、机器学习证明推动数学新发展；编程能力反哺数学实验；中科大《数学实验》PBL 案例丰富。",
        "metadata": {
            "from": "计算机",
            "to": "数学",
            "weight": 0.8,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-028",
        "content": "历史→文学 迁移权重 0.85：文学史、史料批判、作家传记研究深度交叉；语境分析方法通用；案例：复旦《中国文学史》PBL 借鉴历史系口述史方法。",
        "metadata": {
            "from": "历史",
            "to": "文学",
            "weight": 0.85,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-029",
        "content": "文学→历史 迁移权重 0.75：文学反映历史、社会史视角互为镜像；但文学虚构性与历史实证要求存在张力；案例教学时可显式标注差异点。",
        "metadata": {
            "from": "文学",
            "to": "历史",
            "weight": 0.75,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-030",
        "content": "电子→物理 迁移权重 0.8：电路分析、信号处理与电磁学、波动光学相通；实验仪器（示波器/频谱仪）通用；华科《电子技术基础》对分课堂借鉴物理实验设计。",
        "metadata": {
            "from": "电子",
            "to": "物理",
            "weight": 0.8,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-031",
        "content": "医学→心理 迁移权重 0.7：临床心理学、神经心理学、精神病学跨界融合；案例分析、循证医学方法通用；北理工《健康心理学》混合式教学可借鉴。",
        "metadata": {
            "from": "医学",
            "to": "心理",
            "weight": 0.7,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-032",
        "content": "心理→医学 迁移权重 0.65：医患沟通、慢病管理、行为干预等方向有交叉；但心理主观评估与医学客观指标体系差异大，需谨慎迁移。",
        "metadata": {
            "from": "心理",
            "to": "医学",
            "weight": 0.65,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-033",
        "content": "工程→物理 迁移权重 0.78：工程力学、流体力学、热力学等以物理学为基础；建模与仿真能力完全通用；西工大《工程热力学》PBL 案例可双向迁移。",
        "metadata": {
            "from": "工程",
            "to": "物理",
            "weight": 0.78,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-034",
        "content": "经济→管理 迁移权重 0.85：微观经济学、产业组织、博弈论支撑企业战略决策；案例分析、实证研究方法通用；同济《管理经济学》对分课堂案例可迁移。",
        "metadata": {
            "from": "经济",
            "to": "管理",
            "weight": 0.85,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-035",
        "content": "思政→法律 迁移权重 0.8：法理学、宪法学与思想政治教育共享价值观引领；案例：人大《法理学》混合式教学融入社会主义核心价值观。",
        "metadata": {
            "from": "思政",
            "to": "法律",
            "weight": 0.8,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-036",
        "content": "法律→思政 迁移权重 0.7：法治教育、权利义务观与思政课融合；但法学专业训练与思政叙事框架存在差异，迁移时需保留法学严谨性。",
        "metadata": {
            "from": "法律",
            "to": "思政",
            "weight": 0.7,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-037",
        "content": "生物→医学 迁移权重 0.88：解剖学、生理学、生物化学等是医学预科；实验方法（显微镜/离心/培养）通用；案例：医学院《基础医学》PBL 借鉴生物系科研项目。",
        "metadata": {
            "from": "生物",
            "to": "医学",
            "weight": 0.88,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-038",
        "content": "化学→工程 迁移权重 0.6：化工原理、材料工程与化学合成相通；化学反应工程与传质传热通用；但工程侧重规模化与化学侧重分子层面有差异。",
        "metadata": {
            "from": "化学",
            "to": "工程",
            "weight": 0.6,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-039",
        "content": "艺术→文学 迁移权重 0.8：诗歌-音乐、戏剧-文学、绘画-散文多模态互文；审美批评理论通用；案例：南大《艺术与文学》跨学科 PBL 课程成熟模板。",
        "metadata": {
            "from": "艺术",
            "to": "文学",
            "weight": 0.8,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-040",
        "content": "数学→工程 迁移权重 0.9：高等数学、线性代数、概率统计是工程学基础；优化算法、有限元方法通用；同济《高等数学》PBL 案例可迁移至工科专业基础课。",
        "metadata": {
            "from": "数学",
            "to": "工程",
            "weight": 0.9,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-041",
        "content": "历史→经济 迁移权重 0.5：经济史、制度变迁史是交叉点；但历史长周期叙事与经济计量方法差异较大，迁移时需补充方法论桥接说明。",
        "metadata": {
            "from": "历史",
            "to": "经济",
            "weight": 0.5,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-042",
        "content": "艺术→数学 迁移权重 0.3：分形几何、对称群、拓扑学在艺术中有少量应用；研究范式（演绎证明 vs 感性创作）根本不同，迁移价值低，慎用 PBL 案例。",
        "metadata": {
            "from": "艺术",
            "to": "数学",
            "weight": 0.3,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-043",
        "content": "文学→工程 迁移权重 0.25：科技写作、工程说明文档与文学修辞有少量交叉；但文学人文性与工程精确性范式冲突，迁移案例需经严格筛选，慎用。",
        "metadata": {
            "from": "文学",
            "to": "工程",
            "weight": 0.25,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-044",
        "content": "数学→艺术 迁移权重 0.35：黄金比例、几何美学在艺术设计中应用；但数学严格证明与艺术自由表达存在范式冲突，迁移价值有限，需谨慎。",
        "metadata": {
            "from": "数学",
            "to": "艺术",
            "weight": 0.35,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-045",
        "content": "思政→物理 迁移权重 0.2：研究对象（价值观 vs 自然规律）根本不同；除科学伦理、科学史少数切入点外，迁移价值低，不建议直接套用 PBL 案例。",
        "metadata": {
            "from": "思政",
            "to": "物理",
            "weight": 0.2,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-046",
        "content": "化学→文学 迁移权重 0.25：研究对象（分子 vs 文本）差异极大；除科学叙事、科普文学外基本无可迁移内容；PBL 案例设计难度高，慎用。",
        "metadata": {
            "from": "化学",
            "to": "文学",
            "weight": 0.25,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-047",
        "content": "医学→工程 迁移权重 0.45：生物医学工程（BME）是新兴交叉点；医疗器械、人工关节、组织工程等有共通点；但医学临床思维与工程系统思维存在差异。",
        "metadata": {
            "from": "医学",
            "to": "工程",
            "weight": 0.45,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-048",
        "content": "法律→工程 迁移权重 0.3：工程伦理、知识产权法、建设工程合同法等少数交叉；除工程伦理课程外，迁移案例稀缺；PBL 项目需重新设计场景，慎用直接迁移。",
        "metadata": {
            "from": "法律",
            "to": "工程",
            "weight": 0.3,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-049",
        "content": "案例：南大《量子信息》借鉴物理系 PBL 案例，将量子纠缠、量子密钥分发作为驱动问题；学生需完成 Bell 不等式实验设计与论文答辩，迁移权重 0.87。",
        "metadata": {
            "from": "物理",
            "to": "计算机",
            "weight": 0.87,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-050",
        "content": "案例：同济《城市规划》PBL 借鉴环境工程案例，将海绵城市、低碳社区作为驱动问题；学生分组完成 GIS 建模与公众听证，迁移权重 0.82，跨工程-管理。",
        "metadata": {
            "from": "工程",
            "to": "管理",
            "weight": 0.82,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-051",
        "content": "案例：中科大《人工智能与社会伦理》跨计算机-思政 PBL：学生用 NLP 分析 1000 条社会舆情，提交技术伦理评估报告；双向迁移 BOPPPS 模板权重 0.75。",
        "metadata": {
            "from": "计算机",
            "to": "思政",
            "weight": 0.75,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-052",
        "content": "案例：北航《航空航天材料》PBL 案例可迁移至华科《材料成型工艺》：两课共享相图分析、热处理工艺、缺陷分析能力，迁移权重 0.83，跨工程-材料。",
        "metadata": {
            "from": "工程",
            "to": "工程",
            "weight": 0.83,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-053",
        "content": "案例：人大《金融科技》跨经济-计算机 PBL：将区块链智能合约、DeFi 协议作为驱动问题；学生需完成 Solidity 编程与监管沙盒报告，迁移权重 0.8。",
        "metadata": {
            "from": "经济",
            "to": "计算机",
            "weight": 0.8,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-054",
        "content": "数学→音乐 迁移权重 0.55：两者共享模式识别、对称性、抽象结构；但音乐强调感性体验，数学强调形式证明，方法迁移需谨慎。",
        "metadata": {
            "from": "数学",
            "to": "音乐",
            "weight": 0.55,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-055",
        "content": "工程→法律 迁移权重 0.45：工程问题强调解决方案与可行性，法律强调条文与判例推理；仅在'工程伦理''专利法'等交叉点可部分迁移。",
        "metadata": {
            "from": "工程",
            "to": "法律",
            "weight": 0.45,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-056",
        "content": "教育→医学 迁移权重 0.4：医学教学有'标准化病人''Mini-CEX'等独立体系，与教育学的 PBL/对分差异较大；仅在'临床带教反馈'等环节可借鉴。",
        "metadata": {
            "from": "教育",
            "to": "医学",
            "weight": 0.4,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-057",
        "content": "心理学→经济 迁移权重 0.8：行为经济学本身就是交叉学科，决策模型、博弈论、实验方法高度通用；PBL 案例可直接迁移。",
        "metadata": {
            "from": "心理",
            "to": "经济",
            "weight": 0.8,
            "source": "迁移矩阵"
        }
    },
    {
        "id": "mat-058",
        "content": "生物→化学 迁移权重 0.3：研究层级不同(生物偏系统/化学偏分子)；实验方法部分通用(光谱/色谱)，但思维框架差异大，PBL 案例迁移价值低。",
        "metadata": {
            "from": "生物",
            "to": "化学",
            "weight": 0.3,
            "source": "迁移矩阵"
        }
    },
]

# ────────────────────────────────────────────────────────────────
# 1) 教学目标 (dim_teaching_objective) — 10 条
# ────────────────────────────────────────────────────────────────
TEACHING_OBJECTIVE: list[dict[str, Any]] = [
    {
        "id": "obj-001",
        "content": "A 级：教学目标包含知识/能力/素养三维，每条用布鲁姆可测动词（写出/计算/评价/设计），与毕业要求指标点明确对应，难度匹配学情。",
        "metadata": {"dim": "教学目标", "doc_type": "rubric", "level": "A", "source": "三维目标库"},
    },
    {
        "id": "obj-002",
        "content": "B 级：三维目标基本完整，但部分动词不够可测（如'了解''理解'），与毕业指标点对应关系需补充说明。",
        "metadata": {"dim": "教学目标", "doc_type": "rubric", "level": "B", "source": "三维目标库"},
    },
    {
        "id": "obj-003",
        "content": "C 级：仅有笼统的'掌握'、'熟悉'，缺少具体可测动词，与毕业指标点脱节。",
        "metadata": {"dim": "教学目标", "doc_type": "rubric", "level": "C", "source": "三维目标库"},
    },
    {
        "id": "obj-004",
        "content": "D 级：教学目标模糊、不可评，或者缺失。",
        "metadata": {"dim": "教学目标", "doc_type": "rubric", "level": "D", "source": "三维目标库"},
    },
    {
        "id": "obj-005",
        "content": "案例：华南理工《电路原理》三维目标'能运用戴维南定理分析含源二端网络；能搭建仿真电路验证；具备工程伦理意识'。每条动词可测、对标毕业指标点 1.2/2.3/3.1。",
        "metadata": {"dim": "教学目标", "doc_type": "case", "level": "A", "subject": "电子", "source": "教创赛案例库"},
    },
    {
        "id": "obj-006",
        "content": "反例：'了解机器学习基础；掌握深度学习概念'。'了解''掌握'均不可测；未对应毕业指标点；学情难度未说明。",
        "metadata": {"dim": "教学目标", "doc_type": "counter_example", "level": "D", "subject": "计算机", "source": "诊断反例库"},
    },
    {
        "id": "obj-007",
        "content": "布鲁姆可测动词表：知识层（列出/复述/识别）；理解层（解释/归纳/比较）；应用层（执行/实施/使用）；分析层（分析/对比/拆解）；评价层（评估/判断/批评）；创造层（设计/创作/构建）。",
        "metadata": {"dim": "教学目标", "doc_type": "rubric", "level": "A", "source": "三维目标库"},
    },
    {
        "id": "obj-008",
        "content": "改进建议：将'了解 X 概念'改为'能用自己的话解释 X 概念的核心定义'；将'掌握 Y 方法'改为'能独立使用 Y 方法解决 N 类问题'。每条目标加 1 句'学情匹配说明'。",
        "metadata": {"dim": "教学目标", "doc_type": "improvement", "level": "B", "source": "改进模板库"},
    },
    {
        "id": "obj-009",
        "content": "案例：西交大《创新思维训练》'能用双钻模型识别 1 个真实问题；能与团队完成 1 次同理心地图；能产出 1 个可测试原型'。三条全用'能'字句，难度递进。",
        "metadata": {"dim": "教学目标", "doc_type": "case", "level": "A", "subject": "创新", "source": "教创赛案例库"},
    },
    {
        "id": "obj-010",
        "content": "思政融合目标表述：'在理解 X 原理过程中，形成 XX 价值观/工程伦理/科学精神'。与思政元素自然融合，避免生硬贴标签。",
        "metadata": {"dim": "教学目标", "doc_type": "rubric", "level": "A", "source": "思政目标库"},
    },
*TEACHING_OBJECTIVE_APPENDED]

# ────────────────────────────────────────────────────────────────
# 2) 教学内容 (dim_teaching_content) — 10 条
# ────────────────────────────────────────────────────────────────
TEACHING_CONTENT: list[dict[str, Any]] = [
    {
        "id": "con-001",
        "content": "A 级：内容知识体系科学；含前沿/思政元素；容量与学时匹配（±10%）；与教学目标一一对应。",
        "metadata": {"dim": "教学内容", "doc_type": "rubric", "level": "A", "source": "教学内容库"},
    },
    {
        "id": "con-002",
        "content": "B 级：内容基本科学，但前沿性不足（多为 5 年前文献）；与目标对应关系需补强。",
        "metadata": {"dim": "教学内容", "doc_type": "rubric", "level": "B", "source": "教学内容库"},
    },
    {
        "id": "con-003",
        "content": "C 级：内容科学但陈旧；与目标对应不清晰；学时匹配度 ±30%。",
        "metadata": {"dim": "教学内容", "doc_type": "rubric", "level": "C", "source": "教学内容库"},
    },
    {
        "id": "con-004",
        "content": "D 级：内容含错误或严重过时；与目标不对应；学时严重不匹配。",
        "metadata": {"dim": "教学内容", "doc_type": "rubric", "level": "D", "source": "教学内容库"},
    },
    {
        "id": "con-005",
        "content": "案例：复旦《思政+专业融合》将'芯片断供'作为思政案例融入《半导体物理》'PN 结'章节，自然渗透工程伦理与国家战略。",
        "metadata": {"dim": "教学内容", "doc_type": "case", "level": "A", "subject": "思政", "source": "教创赛案例库"},
    },
    {
        "id": "con-006",
        "content": "反例：5G 通信课仅播放 1 小时视频，缺导入、缺案例、缺互动、缺反馈。内容堆砌而非教学设计。",
        "metadata": {"dim": "教学内容", "doc_type": "counter_example", "level": "D", "subject": "电子", "source": "诊断反例库"},
    },
    {
        "id": "con-007",
        "content": "前沿性判据：核心知识点引文距今 ≤3 年；含 1 个 2023+ 研究方向；术语与国际主流教材同步。",
        "metadata": {"dim": "教学内容", "doc_type": "rubric", "level": "A", "source": "内容评估清单"},
    },
    {
        "id": "con-008",
        "content": "学时匹配公式：实际内容时长 ≤ 学时 × 0.85（留 15% 给导入/讨论/答疑）。超 100% 视为不达标。",
        "metadata": {"dim": "教学内容", "doc_type": "rubric", "level": "A", "source": "教学组织库"},
    },
    {
        "id": "con-009",
        "content": "案例：清华《创新管理》'PBL 跨学科迁移参照'章节：把管理学案例映射到工程问题，给出 5 个迁移模板。",
        "metadata": {"dim": "教学内容", "doc_type": "case", "level": "A", "subject": "管理", "source": "教创赛案例库"},
    },
    {
        "id": "con-010",
        "content": "改进建议：补充 1-2 个 2023+ 文献或行业案例；显式列出'内容-目标对应矩阵'（每条目标对应 1-2 个内容点）。",
        "metadata": {"dim": "教学内容", "doc_type": "improvement", "level": "B", "source": "改进模板库"},
    },
*TEACHING_CONTENT_APPENDED]

# ────────────────────────────────────────────────────────────────
# 3) 教学模型 (dim_teaching_model) — 10 条
# ────────────────────────────────────────────────────────────────
TEACHING_MODEL: list[dict[str, Any]] = [
    {
        "id": "mod-001",
        "content": "BOPPPS 模型 6 环节：Bridge-in(导入) → Objective(目标) → Pre-assessment(前测) → Participatory(参与) → Post-assessment(后测) → Summary(小结)。缺一环节即扣 1 档。",
        "metadata": {"dim": "教学模型", "doc_type": "rubric", "level": "A", "model": "BOPPPS", "source": "教学模型库"},
    },
    {
        "id": "mod-002",
        "content": "PBL 7 要素：驱动问题、学生主体、教师引导、学习环境、过程指导、学习成果、多元评价。",
        "metadata": {"dim": "教学模型", "doc_type": "rubric", "level": "A", "model": "PBL", "source": "教学模型库"},
    },
    {
        "id": "mod-003",
        "content": "对分课堂 3 阶段：讲授(精讲) → 内化吸收(独学) → 讨论(对话)。强调一半时间给学生。",
        "metadata": {"dim": "教学模型", "doc_type": "rubric", "level": "A", "model": "对分课堂", "source": "教学模型库"},
    },
    {
        "id": "mod-004",
        "content": "A 级：选用主流模型（BOPPPS/PBL/对分/5E）且环节完整，与内容/目标相适应，文档化清晰。",
        "metadata": {"dim": "教学模型", "doc_type": "rubric", "level": "A", "source": "教学模型库"},
    },
    {
        "id": "mod-005",
        "content": "B 级：选用模型基本合理，但 1-2 个环节时间分配不均或描述模糊。",
        "metadata": {"dim": "教学模型", "doc_type": "rubric", "level": "B", "source": "教学模型库"},
    },
    {
        "id": "mod-006",
        "content": "C 级：模型选择牵强（如用 PBL 教 90 分钟纯理论）；环节缺失超过 1 个；无文档化。",
        "metadata": {"dim": "教学模型", "doc_type": "rubric", "level": "C", "source": "教学模型库"},
    },
    {
        "id": "mod-007",
        "content": "案例：山大《PBL 变式模型》'BOPPPS+PBL 混合'：前 25 分钟 BOPPPS 完成导入/目标/前测，后 65 分钟 PBL 完成项目实施与展示。",
        "metadata": {"dim": "教学模型", "doc_type": "case", "level": "A", "model": "BOPPPS-PBL", "subject": "教育", "source": "教创赛案例库"},
    },
    {
        "id": "mod-008",
        "content": "反例：90 分钟纯理论课用'PBL'模型但无驱动问题、无学生主体——PBL 流于标签。",
        "metadata": {"dim": "教学模型", "doc_type": "counter_example", "level": "D", "model": "PBL", "source": "诊断反例库"},
    },
    {
        "id": "mod-009",
        "content": "5E 模型：Engage(参与) → Explore(探究) → Explain(解释) → Elaborate(拓展) → Evaluate(评价)。多用于科学探究课。",
        "metadata": {"dim": "教学模型", "doc_type": "rubric", "level": "A", "model": "5E", "source": "教学模型库"},
    },
    {
        "id": "mod-010",
        "content": "改进建议：模型选用理由补充 1 段（'为什么选 X 模型而非 Y'）；每个环节显式标注时长；缺哪个环节就补哪个。",
        "metadata": {"dim": "教学模型", "doc_type": "improvement", "level": "B", "source": "改进模板库"},
    },
*TEACHING_MODEL_APPENDED]

# ────────────────────────────────────────────────────────────────
# 4) 教学方法 (dim_teaching_method) — 10 条
# ────────────────────────────────────────────────────────────────
TEACHING_METHOD: list[dict[str, Any]] = [
    {
        "id": "met-001",
        "content": "A 级：教学方法匹配布鲁姆目标层级（低阶配讲授/复述；高阶配案例/项目/辩论）；互动频率 ≥30% 时长；方法多元（≥3 种）。",
        "metadata": {"dim": "教学方法", "doc_type": "rubric", "level": "A", "source": "教学方法库"},
    },
    {
        "id": "met-002",
        "content": "B 级：方法与目标对应基本合理；互动 15-30%；方法 ≥2 种。",
        "metadata": {"dim": "教学方法", "doc_type": "rubric", "level": "B", "source": "教学方法库"},
    },
    {
        "id": "met-003",
        "content": "C 级：方法单一（全程讲授）；互动 <15%；未匹配布鲁姆层级。",
        "metadata": {"dim": "教学方法", "doc_type": "rubric", "level": "C", "source": "教学方法库"},
    },
    {
        "id": "met-004",
        "content": "D 级：无任何教学方法描述，或全程照本宣科。",
        "metadata": {"dim": "教学方法", "doc_type": "rubric", "level": "D", "source": "教学方法库"},
    },
    {
        "id": "met-005",
        "content": "布鲁姆-方法匹配表：记忆（复述/背诵/测验）；理解（讲解/类比/演示）；应用（练习/实验/案例）；分析（拆解/对比/讨论）；评价（辩论/评审/打分）；创造（项目/设计/创作）。",
        "metadata": {"dim": "教学方法", "doc_type": "rubric", "level": "A", "bloom": "all", "source": "教学方法库"},
    },
    {
        "id": "met-006",
        "content": "案例：清华《创新管理》PBL 课堂 4 阶段方法：①团队组建(讨论) ②探究实施(项目) ③成果展示(角色扮演) ④反思评价(同伴互评)。覆盖 4 个布鲁姆层级。",
        "metadata": {"dim": "教学方法", "doc_type": "case", "level": "A", "subject": "管理", "source": "教创赛案例库"},
    },
    {
        "id": "met-007",
        "content": "反例：数据结构课全程 PPT 讲授，学生无任何讨论/练习/项目——互动 0%。",
        "metadata": {"dim": "教学方法", "doc_type": "counter_example", "level": "D", "subject": "计算机", "source": "诊断反例库"},
    },
    {
        "id": "met-008",
        "content": "互动频率计算：互动时长 / 总学时。低于 15% 视为低互动，30% 以上为高互动。",
        "metadata": {"dim": "教学方法", "doc_type": "rubric", "level": "A", "source": "教学方法库"},
    },
    {
        "id": "met-009",
        "content": "高互动方法清单：小组辩论、角色扮演、同伴教学、案例分析、实时投票、翻转课堂。",
        "metadata": {"dim": "教学方法", "doc_type": "rubric", "level": "A", "source": "教学方法库"},
    },
    {
        "id": "met-010",
        "content": "改进建议：把'应用'目标加 1 个实验/案例环节；把'评价'目标加 1 个辩论/评审环节；总互动时长提升到 30%。",
        "metadata": {"dim": "教学方法", "doc_type": "improvement", "level": "B", "source": "改进模板库"},
    },
*TEACHING_METHOD_APPENDED]

# ────────────────────────────────────────────────────────────────
# 5) 教学组织 (dim_teaching_organization) — 10 条
# ────────────────────────────────────────────────────────────────
TEACHING_ORGANIZATION: list[dict[str, Any]] = [
    {
        "id": "org-001",
        "content": "A 级：环节衔接清晰（有显式过渡语句）；时间分配合理（±10% 偏差）；有应急预案（如设备故障/学生掉线）。",
        "metadata": {"dim": "教学组织", "doc_type": "rubric", "level": "A", "source": "教学组织库"},
    },
    {
        "id": "org-002",
        "content": "B 级：环节基本衔接，时间偏差 ≤20%，应急预案缺失或不全。",
        "metadata": {"dim": "教学组织", "doc_type": "rubric", "level": "B", "source": "教学组织库"},
    },
    {
        "id": "org-003",
        "content": "C 级：环节跳跃无过渡；时间偏差 20-40%；无应急预案。",
        "metadata": {"dim": "教学组织", "doc_type": "rubric", "level": "C", "source": "教学组织库"},
    },
    {
        "id": "org-004",
        "content": "D 级：环节混乱；时间偏差 >40%；完全无预案。",
        "metadata": {"dim": "教学组织", "doc_type": "rubric", "level": "D", "source": "教学组织库"},
    },
    {
        "id": "org-005",
        "content": "案例：浙大《组织行为学》'四阶段教学组织'——导入(10min) → 讲授(30min) → 角色扮演(50min) → 对分讨论(30min) → 反思(20min)，每阶段有显式过渡句。",
        "metadata": {"dim": "教学组织", "doc_type": "case", "level": "A", "subject": "心理", "source": "教创赛案例库"},
    },
    {
        "id": "org-006",
        "content": "反例：4 学时连排讲授同一内容，中间无休息、无互动、无小结——学生注意力曲线崩溃。",
        "metadata": {"dim": "教学组织", "doc_type": "counter_example", "level": "D", "source": "诊断反例库"},
    },
    {
        "id": "org-007",
        "content": "过渡语句模板：'刚才我们讨论了 X，接下来我们进入 Y 环节'；'X 理论已经清楚，下面我们用 Y 方法验证'。",
        "metadata": {"dim": "教学组织", "doc_type": "rubric", "level": "B", "source": "教学组织库"},
    },
    {
        "id": "org-008",
        "content": "应急预案清单：投影故障（备用 PPT+纸质讲义）；学生迟到（设 5 分钟缓冲）；网络中断（手机热点）；实验事故（急救包+实验室安全预案）。",
        "metadata": {"dim": "教学组织", "doc_type": "rubric", "level": "A", "source": "教学组织库"},
    },
    {
        "id": "org-009",
        "content": "黄金 7 分钟法则：单个讲授段不超过 7-10 分钟；之后必须有 1 个互动/案例/提问作为'注意力重启'。",
        "metadata": {"dim": "教学组织", "doc_type": "rubric", "level": "A", "source": "教学组织库"},
    },
    {
        "id": "org-010",
        "content": "改进建议：每个环节加 1 句过渡；时间表加 ±10% 缓冲；列 3-5 条应急预案。",
        "metadata": {"dim": "教学组织", "doc_type": "improvement", "level": "B", "source": "改进模板库"},
    },
*TEACHING_ORGANIZATION_APPENDED]

# ────────────────────────────────────────────────────────────────
# 6) 教学评价 (dim_teaching_assessment) — 10 条
# ────────────────────────────────────────────────────────────────
TEACHING_ASSESSMENT: list[dict[str, Any]] = [
    {
        "id": "asm-001",
        "content": "A 级：评价覆盖所有教学目标；形成性评价贯穿全课程（≥3 次）；终结性有量规（rubric）；量规维度 ≥3 档（优秀/良好/合格）。",
        "metadata": {"dim": "教学评价", "doc_type": "rubric", "level": "A", "source": "教学评价库"},
    },
    {
        "id": "asm-002",
        "content": "B 级：评价覆盖大部分目标；形成性 1-2 次；量规 2 档或维度模糊。",
        "metadata": {"dim": "教学评价", "doc_type": "rubric", "level": "B", "source": "教学评价库"},
    },
    {
        "id": "asm-003",
        "content": "C 级：仅终结性考试；无形成性；无量规或量规仅总分。",
        "metadata": {"dim": "教学评价", "doc_type": "rubric", "level": "C", "source": "教学评价库"},
    },
    {
        "id": "asm-004",
        "content": "D 级：无任何评价方案；或仅有'期末考试 100%'。",
        "metadata": {"dim": "教学评价", "doc_type": "rubric", "level": "D", "source": "教学评价库"},
    },
    {
        "id": "asm-005",
        "content": "案例：西交大《创新思维训练》评价方案：平时表现 30%（含 5 次工作日志）+ PBL 项目 50%（含 3 维 rubric）+ 期末反思 20%。形成性贯穿。",
        "metadata": {"dim": "教学评价", "doc_type": "case", "level": "A", "subject": "创新", "source": "教创赛案例库"},
    },
    {
        "id": "asm-006",
        "content": "反例：纯理论课'期末闭卷 100%'，无平时表现、无过程性、无法反映布鲁姆高阶目标。",
        "metadata": {"dim": "教学评价", "doc_type": "counter_example", "level": "D", "source": "诊断反例库"},
    },
    {
        "id": "asm-007",
        "content": "Rubric 模板（5 档）：优秀(90-100)、良好(80-89)、合格(70-79)、不合格(60-69)、待重修(<60)。每档列 3 条可观察证据。",
        "metadata": {"dim": "教学评价", "doc_type": "rubric", "level": "A", "source": "教学评价库"},
    },
    {
        "id": "asm-008",
        "content": "形成性评价 7 种：课堂提问、随堂测验、互评、自评、章节作业、阶段项目、学习日志。每 2 周至少 1 次。",
        "metadata": {"dim": "教学评价", "doc_type": "rubric", "level": "A", "source": "教学评价库"},
    },
    {
        "id": "asm-009",
        "content": "目标-评价对应矩阵：每条教学目标至少 1 个评价任务；高阶目标（分析/评价/创造）必须有开放式任务（项目/论文/案例）。",
        "metadata": {"dim": "教学评价", "doc_type": "rubric", "level": "A", "source": "教学评价库"},
    },
    {
        "id": "asm-010",
        "content": "改进建议：平时表现 30%；PBL/项目 50%；期末 20%；每项给 3 档 rubric（优秀/良好/合格）+ 3 条证据。",
        "metadata": {"dim": "教学评价", "doc_type": "improvement", "level": "B", "source": "改进模板库"},
    },
*TEACHING_ASSESSMENT_APPENDED]

# ────────────────────────────────────────────────────────────────
# 7) 跨学科迁移相似度矩阵 (matrix_cross_subject) — 8 条
# ────────────────────────────────────────────────────────────────
CROSS_SUBJECT_MATRIX: list[dict[str, Any]] = [
    {
        "id": "mat-001",
        "content": "历史→政治学 迁移权重 0.9：两个学科都强调史料分析、价值判断、叙事能力。PBL 案例可双向迁移。",
        "metadata": {"from": "历史", "to": "政治学", "weight": 0.9, "source": "迁移矩阵"},
    },
    {
        "id": "mat-002",
        "content": "物理→工程 迁移权重 0.85：物理原理直接应用于工程问题。实验设计、误差分析能力通用。",
        "metadata": {"from": "物理", "to": "工程", "weight": 0.85, "source": "迁移矩阵"},
    },
    {
        "id": "mat-003",
        "content": "化学→生物 迁移权重 0.7：分子层面机理相通；实验方法（光谱/色谱）几乎完全通用。",
        "metadata": {"from": "化学", "to": "生物", "weight": 0.7, "source": "迁移矩阵"},
    },
    {
        "id": "mat-004",
        "content": "计算机→信管 迁移权重 0.8：算法、数据结构、信息系统设计能力通用；信管侧重业务建模。",
        "metadata": {"from": "计算机", "to": "信管", "weight": 0.8, "source": "迁移矩阵"},
    },
    {
        "id": "mat-005",
        "content": "数学→物理 迁移权重 0.95：数学语言是物理学的基石。微积分/线性代数/概率论完全通用。",
        "metadata": {"from": "数学", "to": "物理", "weight": 0.95, "source": "迁移矩阵"},
    },
    {
        "id": "mat-006",
        "content": "管理学→教育学 迁移权重 0.75：组织行为、激励理论、人力资源管理等可迁移到教学管理。",
        "metadata": {"from": "管理", "to": "教育", "weight": 0.75, "source": "迁移矩阵"},
    },
    {
        "id": "mat-007",
        "content": "历史→化学 迁移权重 0.2：研究对象差异极大，迁移价值低。实验/推理方法不能直接套用。",
        "metadata": {"from": "历史", "to": "化学", "weight": 0.2, "source": "迁移矩阵"},
    },
    {
        "id": "mat-008",
        "content": "艺术→计算机 迁移权重 0.6：数字媒体、交互设计、人机交互是新兴交叉点；但艺术美学与算法思维差异大。",
        "metadata": {"from": "艺术", "to": "计算机", "weight": 0.6, "source": "迁移矩阵"},
    },
*CROSS_SUBJECT_MATRIX_APPENDED]

# ────────────────────────────────────────────────────────────────
# 7 个 collection 的注册表
# ────────────────────────────────────────────────────────────────
COLLECTIONS: dict[str, list[dict[str, Any]]] = {
    "dim_teaching_objective": TEACHING_OBJECTIVE,
    "dim_teaching_content": TEACHING_CONTENT,
    "dim_teaching_model": TEACHING_MODEL,
    "dim_teaching_method": TEACHING_METHOD,
    "dim_teaching_organization": TEACHING_ORGANIZATION,
    "dim_teaching_assessment": TEACHING_ASSESSMENT,
    "matrix_cross_subject": CROSS_SUBJECT_MATRIX,
}

# 维度名 → collection 名 的映射（业务代码用维度名检索）
DIM_TO_COLLECTION: dict[str, str] = {
    "教学目标": "dim_teaching_objective",
    "教学内容": "dim_teaching_content",
    "教学模型": "dim_teaching_model",
    "教学方法": "dim_teaching_method",
    "教学组织": "dim_teaching_organization",
    "教学评价": "dim_teaching_assessment",
}


__all__ = [
    "COLLECTIONS",
    "DIM_TO_COLLECTION",
    "TEACHING_OBJECTIVE",
    "TEACHING_CONTENT",
    "TEACHING_MODEL",
    "TEACHING_METHOD",
    "TEACHING_ORGANIZATION",
    "TEACHING_ASSESSMENT",
    "CROSS_SUBJECT_MATRIX",
]
