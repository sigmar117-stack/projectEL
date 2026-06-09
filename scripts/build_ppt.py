# -*- coding: utf-8 -*-
"""
Build Snapshot Pi Project Presentation
Clean, minimal, modern dark-theme deck
"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pathlib import Path
import os

# -- Color Palette --
BG_DARK      = RGBColor(0x0A, 0x0E, 0x1A)
BG_CARD      = RGBColor(0x12, 0x18, 0x28)
ACCENT_CYAN  = RGBColor(0x00, 0xD4, 0xFF)
ACCENT_PURPLE= RGBColor(0xA7, 0x8B, 0xFA)
ACCENT_GREEN = RGBColor(0x34, 0xD3, 0x99)
WHITE        = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT_GRAY   = RGBColor(0xB0, 0xB8, 0xC4)
DARK_GRAY    = RGBColor(0x6B, 0x72, 0x80)
SUBTLE_LINE  = RGBColor(0x1E, 0x26, 0x38)
ORANGE_ACCENT= RGBColor(0xF5, 0x9E, 0x0B)

prs = Presentation()
prs.slide_width  = Inches(13.333)
prs.slide_height = Inches(7.5)

Path('./out').mkdir(exist_ok=True)

# -- Helper functions --

def dark_bg(slide):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = BG_DARK

def add_accent_bar(slide, left, top, width, height, color=ACCENT_CYAN):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    return shape

def add_card(slide, left, top, width, height):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = BG_CARD
    shape.line.fill.background()
    return shape

def add_text_box(slide, left, top, width, height, text, font_size=18, color=WHITE,
                 bold=False, alignment=PP_ALIGN.LEFT, font_name='Microsoft YaHei'):
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.color.rgb = color
    p.font.bold = bold
    p.font.name = font_name
    p.alignment = alignment
    return txBox

def add_multiline_box(slide, left, top, width, height, lines, font_size=16,
                      color=WHITE, line_spacing=1.5, font_name='Microsoft YaHei'):
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    for i, line_text in enumerate(lines):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.text = line_text
        p.font.size = Pt(font_size)
        p.font.color.rgb = color
        p.font.name = font_name
        p.space_after = Pt(font_size * (line_spacing - 1))
    return txBox

def add_subtitle(slide, text, left=Inches(1), top=Inches(0.3), font_size=14):
    return add_text_box(slide, left, top, Inches(6), Inches(0.4), text,
                        font_size=font_size, color=ACCENT_CYAN, bold=True)

def add_page_number(slide, num, total):
    add_text_box(slide, Inches(11.5), Inches(7.0), Inches(1.5), Inches(0.4),
                 f'{num} / {total}', font_size=10, color=DARK_GRAY,
                 alignment=PP_ALIGN.RIGHT)

TOTAL = 14

# =====================================================================
# SLIDE 1: COVER
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
dark_bg(slide)
add_accent_bar(slide, Inches(0), Inches(0), prs.slide_width, Inches(0.06), ACCENT_CYAN)

# Stylized pi circle
circle = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(5.6), Inches(1.2),
                                 Inches(2.2), Inches(2.2))
circle.fill.solid()
circle.fill.fore_color.rgb = BG_CARD
circle.line.color.rgb = ACCENT_CYAN
circle.line.width = Pt(3)
add_text_box(slide, Inches(5.6), Inches(1.4), Inches(2.2), Inches(1.8),
             'π', font_size=72, color=ACCENT_CYAN, bold=True,
             alignment=PP_ALIGN.CENTER)

add_text_box(slide, Inches(1.5), Inches(3.6), Inches(10.3), Inches(1.0),
             'Snapshot Pi', font_size=56, color=WHITE, bold=True,
             alignment=PP_ALIGN.CENTER)
add_text_box(slide, Inches(2.5), Inches(4.6), Inches(8.3), Inches(0.6),
             '你的第二大脑 × 启发式导师 —— 智能辅助学习生态系统',
             font_size=22, color=LIGHT_GRAY, alignment=PP_ALIGN.CENTER)
# The above unicode is: 你的第二大脑 x 启发式导师 —— 智能辅助学习生态系统

add_accent_bar(slide, Inches(4), Inches(5.5), Inches(5.3), Inches(0.04), ACCENT_CYAN)
add_text_box(slide, Inches(1), Inches(5.9), Inches(11.3), Inches(0.4),
             '开发者与终身学习者的 AI 原生学习伴侣',
             font_size=16, color=DARK_GRAY, alignment=PP_ALIGN.CENTER)

add_page_number(slide, 1, TOTAL)

# =====================================================================
# SLIDE 2: PROBLEM & POSITIONING
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
dark_bg(slide)
add_accent_bar(slide, Inches(0), Inches(0), prs.slide_width, Inches(0.04), ACCENT_CYAN)
add_subtitle(slide, '背景与定位')
add_text_box(slide, Inches(1), Inches(0.9), Inches(11), Inches(0.8),
             '信息爆炸时代，学习为什么越来越难？', font_size=36, color=WHITE, bold=True)

problems = [
    ('\U0001f4c4  信息过载', '海量内容碎片化\n收集从不停止，内化从未开始'),
    ('\U0001f916  AI 的陷阱', '传统 AI 直接给答案\n剥夺了主动思考的过程'),
    ('\U0001f504  遗忘曲线', '学过的知识逐渐消散\n缺乏科学的复习机制'),
]
for i, (title, desc) in enumerate(problems):
    left = Inches(1 + i * 3.8)
    top = Inches(2.2)
    add_card(slide, left, top, Inches(3.4), Inches(2.0))
    add_text_box(slide, left + Inches(0.3), top + Inches(0.2), Inches(2.8), Inches(0.5),
                 title, font_size=20, color=ACCENT_CYAN, bold=True)
    add_multiline_box(slide, left + Inches(0.3), top + Inches(0.8), Inches(2.8), Inches(1.0),
                      desc.split('\n'), font_size=14, color=LIGHT_GRAY, line_spacing=1.6)

add_text_box(slide, Inches(5.8), Inches(4.4), Inches(1.7), Inches(0.5),
             '▼', font_size=28, color=ACCENT_CYAN, alignment=PP_ALIGN.CENTER)

add_card(slide, Inches(1), Inches(5.0), Inches(11.3), Inches(1.8))
add_accent_bar(slide, Inches(1), Inches(5.0), Inches(0.06), Inches(1.8), ACCENT_CYAN)
add_text_box(slide, Inches(1.5), Inches(5.2), Inches(10), Inches(0.5),
             '\U0001f3af  Snapshot Pi 的答案', font_size=22, color=ACCENT_CYAN, bold=True)
add_multiline_box(slide, Inches(1.5), Inches(5.7), Inches(10), Inches(0.9),
                  ['不只是一个工具，而是一个陪伴你成长的学习生态系统。',
                   '启发式引导 → 主动思考 → 自动沉淀知识 → 科学复习 → 常青记忆'],
                  font_size=15, color=LIGHT_GRAY, line_spacing=1.5)

add_page_number(slide, 2, TOTAL)

# =====================================================================
# SLIDE 3: TARGET AUDIENCE
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
dark_bg(slide)
add_accent_bar(slide, Inches(0), Inches(0), prs.slide_width, Inches(0.04), ACCENT_CYAN)
add_subtitle(slide, '面向对象')
add_text_box(slide, Inches(1), Inches(0.9), Inches(11), Inches(0.8),
             '为谁而建？', font_size=36, color=WHITE, bold=True)

audiences = [
    ('\U0001f468‍\U0001f4bb  开发者',
     '希望深入理解技术原理\n不满足于“复制粘贴”\n追求系统性知识内化'),
    ('\U0001f4da  终身学习者',
     '持续学习新领域的自主学习者\n需要科学的复习与记忆管理\n希望建立个人知识体系'),
    ('\U0001f91d  协作者',
     '需要在团队中分享知识网络\n可视化工作流促进知识协作\n低代码降低 AI 编排门槛'),
]

for i, (title, desc) in enumerate(audiences):
    left = Inches(1 + i * 3.8)
    top = Inches(2.2)
    add_card(slide, left, top, Inches(3.4), Inches(3.2))
    add_accent_bar(slide, left, top, Inches(3.4), Inches(0.04),
                   [ACCENT_CYAN, ACCENT_PURPLE, ACCENT_GREEN][i])
    add_text_box(slide, left + Inches(0.3), top + Inches(0.3), Inches(2.8), Inches(0.5),
                 title, font_size=22, color=WHITE, bold=True)
    add_multiline_box(slide, left + Inches(0.3), top + Inches(1.0), Inches(2.8), Inches(1.8),
                      desc.split('\n'), font_size=14, color=LIGHT_GRAY, line_spacing=1.7)

add_text_box(slide, Inches(1), Inches(5.8), Inches(11.3), Inches(0.6),
             '无论角色如何，Snapshot Pi 的核心理念始终不变：让 AI 引导你思考，而不是替你思考。',
             font_size=15, color=DARK_GRAY, alignment=PP_ALIGN.CENTER)

add_page_number(slide, 3, TOTAL)

# =====================================================================
# SLIDE 4: CORE FEATURES OVERVIEW (4 pillars)
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
dark_bg(slide)
add_accent_bar(slide, Inches(0), Inches(0), prs.slide_width, Inches(0.04), ACCENT_CYAN)
add_subtitle(slide, '核心功能')
add_text_box(slide, Inches(1), Inches(0.9), Inches(11), Inches(0.8),
             '四大核心支柱', font_size=36, color=WHITE, bold=True)

features = [
    ('\U0001f9e0', '启发式 AI 对话', '苏格拉底式引导教学\n多模型灵活切换\n智能多模态拦截', ACCENT_CYAN),
    ('⚡', '低代码工作流画板', '可视化拖拽连线\n一键编译热重载\nAI 自我演化工作流', ACCENT_PURPLE),
    ('\U0001f332', '常青知识库', '双轨遗忘曲线算法\nSM-2 间隔复习\n自动归档与链接重写', ACCENT_GREEN),
    ('\U0001f4f1', 'QQ 个人助理', '移动端学习闭环\n公式渲染与自测\n数据仪表盘周报', ORANGE_ACCENT),
]

positions = [
    (Inches(1), Inches(2.1)),
    (Inches(6.7), Inches(2.1)),
    (Inches(1), Inches(4.7)),
    (Inches(6.7), Inches(4.7)),
]

for (emoji, title, desc, color), (left, top) in zip(features, positions):
    add_card(slide, left, top, Inches(5.4), Inches(2.2))
    add_accent_bar(slide, left, top, Inches(0.06), Inches(2.2), color)
    add_text_box(slide, left + Inches(0.4), top + Inches(0.2), Inches(0.6), Inches(0.5),
                 emoji, font_size=28, color=color)
    add_text_box(slide, left + Inches(1.1), top + Inches(0.25), Inches(3.8), Inches(0.5),
                 title, font_size=20, color=WHITE, bold=True)
    add_multiline_box(slide, left + Inches(0.4), top + Inches(0.9), Inches(4.6), Inches(1.2),
                      desc.split('\n'), font_size=13, color=LIGHT_GRAY, line_spacing=1.7)

add_page_number(slide, 4, TOTAL)

# =====================================================================
# SLIDE 5: FEATURE - Heuristic AI Dialogue
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
dark_bg(slide)
add_accent_bar(slide, Inches(0), Inches(0), prs.slide_width, Inches(0.04), ACCENT_CYAN)
add_subtitle(slide, '功能详解 ·  启发式 AI 对话')
add_text_box(slide, Inches(1), Inches(0.9), Inches(8), Inches(0.8),
             '不是给你答案，而是教你找到答案', font_size=34, color=WHITE, bold=True)

add_card(slide, Inches(1), Inches(2.0), Inches(5.8), Inches(4.5))
add_accent_bar(slide, Inches(1), Inches(2.0), Inches(5.8), Inches(0.04), ACCENT_CYAN)
points = [
    '\U0001f539  启发式教学导师',
    '    AI 以提问和引导代替直接给答案，帮助用户自主推导',
    '',
    '\U0001f539  多会话与预设工厂',
    '    内置“启发式导师”、“代码专家”等预设角色',
    '    支持灵活切换不同大模型',
    '',
    '\U0001f539  智能多模态拦截',
    '    上传图片 → 自动调用多模态子智能体',
    '    → 静默补充为对话上下文',
    '    突破主模型的视觉输入限制',
]
add_multiline_box(slide, Inches(1.4), Inches(2.3), Inches(5.0), Inches(4.0),
                  points, font_size=14, color=LIGHT_GRAY, line_spacing=1.3)

add_card(slide, Inches(7.3), Inches(2.0), Inches(5.0), Inches(4.5))
add_text_box(slide, Inches(7.8), Inches(2.3), Inches(4.0), Inches(0.5),
             '\U0001f4a1 对话示例', font_size=18, color=ACCENT_CYAN, bold=True)
convo = [
    '\U0001f464 用户：这段代码怎么优化？',
    '',
    '\U0001f916 Snapshot Pi：',
    '   我注意到你用了嵌套循环。',
    '   你觉得这两层循环各自在做什么？',
    '   有没有可能减少其中一层的遍历？',
    '',
    '\U0001f464 用户：嗯...外层是遍历列表，',
    '   内层是对比查找...',
    '',
    '\U0001f916 Snapshot Pi：',
    '   对的。对比查找的本质是什么？',
    '   如果数据有序，你会想到什么？',
    '',
    '✨ 引导而非灌输，让思考发生'
]
add_multiline_box(slide, Inches(7.8), Inches(2.8), Inches(4.2), Inches(3.5),
                  convo, font_size=12, color=LIGHT_GRAY, line_spacing=1.2)

add_page_number(slide, 5, TOTAL)

# =====================================================================
# SLIDE 6: FEATURE - Low-code Workflow Canvas
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
dark_bg(slide)
add_accent_bar(slide, Inches(0), Inches(0), prs.slide_width, Inches(0.04), ACCENT_PURPLE)
add_subtitle(slide, '功能详解 ·  低代码工作流画板')
add_text_box(slide, Inches(1), Inches(0.9), Inches(11), Inches(0.8),
             '拖拽连线，让 AI 技能可视化编排', font_size=34, color=WHITE, bold=True)

cols_data = [
    ('\U0001f3a8  可视化画布', ACCENT_PURPLE,
     ['图形化拖拽连线界面',
      '连接不同节点搭建',
      '复杂自动化流程',
      '基于 React Flow 实现']),
    ('⚡  一键编译热重载', ACCENT_GREEN,
     ['画布工作流一键编译',
      '生成智能体标准技能文件',
      '即时热加载生效',
      '无需重启服务']),
    ('\U0001f504  自我演化能力', ACCENT_CYAN,
     ['AI 根据用户反馈',
      '自动生成或修改',
      '自身的可视化工作流',
      '实现 B环 演化闭环']),
]

for i, (title, color, items) in enumerate(cols_data):
    left = Inches(1 + i * 3.8)
    top = Inches(2.1)
    add_card(slide, left, top, Inches(3.4), Inches(3.6))
    add_accent_bar(slide, left, top, Inches(3.4), Inches(0.04), color)
    add_text_box(slide, left + Inches(0.3), top + Inches(0.3), Inches(2.8), Inches(0.5),
                 title, font_size=20, color=color, bold=True)
    add_multiline_box(slide, left + Inches(0.3), top + Inches(1.0), Inches(2.8), Inches(2.2),
                      items, font_size=14, color=LIGHT_GRAY, line_spacing=1.8)

add_card(slide, Inches(1), Inches(6.0), Inches(11.3), Inches(0.9))
add_text_box(slide, Inches(1.5), Inches(6.15), Inches(10.3), Inches(0.6),
             '\U0001f517  双环演化：A环（用户可视化定制） + B环（AI 通过 write_workflow 自我进化） = 技能持续生长',
             font_size=15, color=ACCENT_CYAN, bold=True, alignment=PP_ALIGN.CENTER)

add_page_number(slide, 6, TOTAL)

# =====================================================================
# SLIDE 7: FEATURE - Dual-track Forgetting Curve Knowledge Base
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
dark_bg(slide)
add_accent_bar(slide, Inches(0), Inches(0), prs.slide_width, Inches(0.04), ACCENT_GREEN)
add_subtitle(slide, '功能详解 ·  双轨遗忘曲线常青知识库')
add_text_box(slide, Inches(1), Inches(0.9), Inches(11), Inches(0.8),
             '让知识像常青树一样，持续生长不被遗忘', font_size=34, color=WHITE, bold=True)

items_left = [
    ('\U0001f4ca  智能置信度评估', ACCENT_CYAN,
     '指数衰减遗忘模型实时评估知识掌握程度\n根据复习互动动态提升置信度'),
    ('\U0001f4c1  自动归档与链接重写', ACCENT_PURPLE,
     '置信度衰减至临界值 → 自动触发归档\n智能重写知识库双向链接 → 保持核心知识网“常青”'),
    ('\U0001f9e9  SM-2 间隔重复复习', ACCENT_GREEN,
     '基于 SM-2 算法调度个人笔记复习\n提供置信度徽章反馈'),
]

for i, (title, color, desc) in enumerate(items_left):
    top = Inches(2.0 + i * 1.7)
    add_card(slide, Inches(1), top, Inches(7.5), Inches(1.4))
    add_accent_bar(slide, Inches(1), top, Inches(0.06), Inches(1.4), color)
    add_text_box(slide, Inches(1.4), top + Inches(0.15), Inches(3.5), Inches(0.4),
                 title, font_size=18, color=color, bold=True)
    add_multiline_box(slide, Inches(1.4), top + Inches(0.6), Inches(6.8), Inches(0.7),
                      desc.split('\n'), font_size=13, color=LIGHT_GRAY, line_spacing=1.5)

add_card(slide, Inches(9), Inches(2.0), Inches(3.8), Inches(4.8))
add_text_box(slide, Inches(9.3), Inches(2.2), Inches(3.2), Inches(0.5),
             '\U0001f4d0 知识生命周期', font_size=16, color=ACCENT_GREEN, bold=True)
flow = [
    '┌──────────────┐',
    '│  收集与提炼   │',
    '└──────┬───────┘',
    '       ▼',
    '┌──────────────┐',
    '│  置信度评估   │',
    '│  (指数衰减)   │',
    '└──────┬───────┘',
    '       ▼',
    '  ┌────┬────┐',
    '  ▼         ▼',
    '┌────┐   ┌──────┐',
    '│常青 │   │ 归档  │',
    '│知识 │   │ 存储  │',
    '└────┘   └──────┘',
    '  │         │',
    '  ▼         ▼',
    '┌────────────────┐',
    '│  SM-2 复习调度  │',
    '└────────────────┘',
]
add_multiline_box(slide, Inches(9.3), Inches(2.8), Inches(3.2), Inches(3.8),
                  flow, font_size=10, color=LIGHT_GRAY, line_spacing=1.0, font_name='Consolas')

add_page_number(slide, 7, TOTAL)

# =====================================================================
# SLIDE 8: FEATURE - QQ Personal Assistant
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
dark_bg(slide)
add_accent_bar(slide, Inches(0), Inches(0), prs.slide_width, Inches(0.04), ORANGE_ACCENT)
add_subtitle(slide, '功能详解 ·  QQ 个人助理')
add_text_box(slide, Inches(1), Inches(0.9), Inches(11), Inches(0.8),
             '随身携带的学习伴侣，移动端学习闭环', font_size=34, color=WHITE, bold=True)

qq_features = [
    ('\U0001f4d0  公式渲染与分段发送',
     '支持 LaTeX 数学公式\n自动渲染为图片发送\n长文本感知段落边界自动分段', ACCENT_CYAN),
    ('\U0001f4dd  聊天知识沉淀',
     '自动提炼 QQ 聊天中\n的高价值知识信息\n后台生成 Wiki 概念卡片', ACCENT_PURPLE),
    ('\U0001f9ea  移动自测系统',
     '根据最薄弱知识点主动出题\n作答结果反馈至遗忘曲线模型\n奖惩机制累积学习经验值 XP', ACCENT_GREEN),
    ('\U0001f4ca  数据仪表盘',
     '定期整理自测打卡趋势\n生成薄弱点分析\n自动推送学习周报', ORANGE_ACCENT),
]

for i, (title, desc, color) in enumerate(qq_features):
    left = Inches(1 + i * 3.05)
    top = Inches(2.1)
    add_card(slide, left, top, Inches(2.7), Inches(3.8))
    add_accent_bar(slide, left, top, Inches(2.7), Inches(0.04), color)
    add_text_box(slide, left + Inches(0.25), top + Inches(0.3), Inches(2.2), Inches(0.6),
                 title, font_size=16, color=color, bold=True)
    add_multiline_box(slide, left + Inches(0.25), top + Inches(1.1), Inches(2.2), Inches(2.2),
                      desc.split('\n'), font_size=12, color=LIGHT_GRAY, line_spacing=1.7)

add_text_box(slide, Inches(1), Inches(6.3), Inches(11.3), Inches(0.5),
             '\U0001f4ac  “在 QQ 上，它不只是聊天机器人——它是你的私人导师、测验官和知识管家。”',
             font_size=15, color=DARK_GRAY, alignment=PP_ALIGN.CENTER)

add_page_number(slide, 8, TOTAL)

# =====================================================================
# SLIDE 9: HIGHLIGHT - "Everything is a Skill"
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
dark_bg(slide)
add_accent_bar(slide, Inches(0), Inches(0), prs.slide_width, Inches(0.04), ACCENT_CYAN)
add_subtitle(slide, '核心特色')
add_text_box(slide, Inches(1), Inches(0.9), Inches(11), Inches(0.8),
             '\U0001f31f 特色一：“一切皆 Skill” —— 让智能体真正拥有主体性',
             font_size=30, color=WHITE, bold=True)

add_card(slide, Inches(1), Inches(2.0), Inches(11.3), Inches(1.6))
add_accent_bar(slide, Inches(1), Inches(2.0), Inches(0.06), Inches(1.6), ACCENT_CYAN)
add_multiline_box(slide, Inches(1.5), Inches(2.2), Inches(10.3), Inches(1.3),
                  ['核心理念：行为应当由 Skill / Tool / Sub-Agent 驱动，而非硬编码的宿主代码驱动。',
                   '后端只提供原子工具（发送消息、查询数据库），编排权和决策权完全交还给搭载了 Skill 的 AI Agent。'],
                  font_size=16, color=WHITE, line_spacing=1.6)

add_text_box(slide, Inches(1), Inches(3.9), Inches(5), Inches(0.5),
             '❌  传统硬编码做法', font_size=18, color=RGBColor(0xEF, 0x44, 0x44), bold=True)
add_text_box(slide, Inches(7.5), Inches(3.9), Inches(5), Inches(0.5),
             '✅  Snapshot Pi 的 Skill 架构', font_size=18, color=ACCENT_GREEN, bold=True)

traditional = [
    '测验流程用 setTimeout 硬编码控制',
    '提炼 Prompt 写死在 TS 代码中',
    '识图逻辑作为拦截器硬编码',
    '新增功能需要改后端代码并重启',
]
skill_way = [
    '测验 = quiz-manager 技能 + trigger_quiz 工具',
    '提炼 = extract_knowledge 技能 + 原子工具',
    '识图 = vision-subagent + 通用编排层',
    '新增功能 = 编写 SKILL.md → 即插即用',
]

for i, (t, s) in enumerate(zip(traditional, skill_way)):
    top = Inches(4.5 + i * 0.6)
    add_text_box(slide, Inches(1.2), top, Inches(5.5), Inches(0.5),
                 f'  {t}', font_size=13, color=LIGHT_GRAY)
    add_text_box(slide, Inches(7.2), top, Inches(5.5), Inches(0.5),
                 f'  {s}', font_size=13, color=LIGHT_GRAY)

add_page_number(slide, 9, TOTAL)

# =====================================================================
# SLIDE 10: HIGHLIGHT - Dual-loop Evolution
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
dark_bg(slide)
add_accent_bar(slide, Inches(0), Inches(0), prs.slide_width, Inches(0.04), ACCENT_PURPLE)
add_subtitle(slide, '核心特色')
add_text_box(slide, Inches(1), Inches(0.9), Inches(11), Inches(0.8),
             '\U0001f31f 特色二：双环演化 —— 用户与 AI 共同成长',
             font_size=30, color=WHITE, bold=True)

# A Ring
add_card(slide, Inches(1), Inches(2.1), Inches(5.4), Inches(3.8))
add_accent_bar(slide, Inches(1), Inches(2.1), Inches(5.4), Inches(0.04), ACCENT_CYAN)
add_text_box(slide, Inches(1.4), Inches(2.3), Inches(4.6), Inches(0.5),
             '\U0001f170️  A环：用户可视化定制', font_size=22, color=ACCENT_CYAN, bold=True)
a_items = [
    '在 React Flow 画板上拖拽节点',
    '自定义测验、提炼、周报等复杂行为',
    '一键编译生成 SKILL.md 技能文件',
    '即时热加载，无需重启服务',
    '「答对送称号」等趣味工作流随心定制',
]
add_multiline_box(slide, Inches(1.4), Inches(2.9), Inches(4.6), Inches(2.5),
                  a_items, font_size=14, color=LIGHT_GRAY, line_spacing=1.8)

# B Ring
add_card(slide, Inches(7), Inches(2.1), Inches(5.4), Inches(3.8))
add_accent_bar(slide, Inches(7), Inches(2.1), Inches(5.4), Inches(0.04), ACCENT_PURPLE)
add_text_box(slide, Inches(7.4), Inches(2.3), Inches(4.6), Inches(0.5),
             '\U0001f171️  B环：AI 自我演化', font_size=22, color=ACCENT_PURPLE, bold=True)
b_items = [
    'AI 发现自身效果不佳 → 自主调用',
    'write_workflow 工具修改技能',
    '重新生成 SKILL.md 实现自我升级',
    '如：识别不了新网络用语？',
    'AI 自己更新提炼规则',
]
add_multiline_box(slide, Inches(7.4), Inches(2.9), Inches(4.6), Inches(2.5),
                  b_items, font_size=14, color=LIGHT_GRAY, line_spacing=1.8)

add_card(slide, Inches(1), Inches(6.2), Inches(11.3), Inches(0.7))
add_text_box(slide, Inches(1.5), Inches(6.3), Inches(10.3), Inches(0.5),
             '♾️  双环并行运转 → 用户定制能力 + AI 自我进化能力 → 系统持续生长，永不僵化',
             font_size=15, color=ACCENT_CYAN, bold=True, alignment=PP_ALIGN.CENTER)

add_page_number(slide, 10, TOTAL)

# =====================================================================
# SLIDE 11: ARCHITECTURE OVERVIEW
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
dark_bg(slide)
add_accent_bar(slide, Inches(0), Inches(0), prs.slide_width, Inches(0.04), ACCENT_CYAN)
add_subtitle(slide, '技术架构')
add_text_box(slide, Inches(1), Inches(0.9), Inches(11), Inches(0.8),
             '四层架构，松耦合高内聚', font_size=34, color=WHITE, bold=True)

layers = [
    ('移动辅助端 ·  QQ Bot',
     'NapCatQQ 协议适配 ·  个人 QQ 绑定 ·  随时随地接入',
     ACCENT_GREEN, Inches(2.0)),
    ('智能体内核 ·  Pi SDK',
     '技能编译与热重载 ·  多 Agent 编排 ·  Sub-Agent 会话管理',
     ACCENT_PURPLE, Inches(3.2)),
    ('后端网关层 ·  Backend',
     'Express REST API ·  Socket.io 实时双向通信 ·  多会话管理',
     ORANGE_ACCENT, Inches(4.4)),
    ('前端交互层 ·  Frontend',
     'React + Vite ·  毛玻璃 Glassmorphism ·  多窗口拖拽分栏工作区',
     ACCENT_CYAN, Inches(5.6)),
]

for label, desc, color, top in layers:
    add_card(slide, Inches(1.5), top, Inches(10.3), Inches(1.0))
    add_accent_bar(slide, Inches(1.5), top, Inches(0.06), Inches(1.0), color)
    add_text_box(slide, Inches(2.0), top + Inches(0.1), Inches(4.0), Inches(0.5),
                 label, font_size=18, color=color, bold=True)
    add_text_box(slide, Inches(6.0), top + Inches(0.25), Inches(5.5), Inches(0.5),
                 desc, font_size=13, color=LIGHT_GRAY)

for y in [Inches(3.0), Inches(4.2), Inches(5.4)]:
    add_text_box(slide, Inches(6.2), y, Inches(1), Inches(0.4),
                 '⇅', font_size=18, color=DARK_GRAY, alignment=PP_ALIGN.CENTER)

add_page_number(slide, 11, TOTAL)

# =====================================================================
# SLIDE 12: TECH STACK
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
dark_bg(slide)
add_accent_bar(slide, Inches(0), Inches(0), prs.slide_width, Inches(0.04), ACCENT_CYAN)
add_subtitle(slide, '技术栈')
add_text_box(slide, Inches(1), Inches(0.9), Inches(11), Inches(0.8),
             '核心技术选型', font_size=34, color=WHITE, bold=True)

tech_categories = [
    ('\U0001f3a8  前端', [
        'React 18 + TypeScript',
        'Vite 构建工具',
        '@xyflow/react (React Flow) 画布',
        'Socket.io Client 实时通信',
        'Lucide React 图标库',
        'Glassmorphism 毛玻璃视觉',
    ], ACCENT_CYAN),
    ('⚙️  后端 & 网关', [
        'Node.js + Express',
        'Socket.io Server',
        'TypeBox 强类型校验',
        'fs-extra 文件管理',
        '16 个 REST API 端点',
        'tsx watch 热重启',
    ], ACCENT_PURPLE),
    ('\U0001f9e0  AI 内核', [
        'Pi Agent SDK',
        '多供应商大模型适配器',
        'SM-2 遗忘曲线算法',
        '指数衰减置信度模型',
        'Sub-Agent 编排框架',
        'Skill 动态编译引擎',
    ], ACCENT_GREEN),
    ('\U0001f527  基础设施', [
        'NapCatQQ 协议适配',
        'KaTeX 数学公式渲染',
        'Puppeteer 无头浏览器',
        'npm workspaces Monorepo',
        '自适应环境对齐工具',
        'MIT 开源许可',
    ], ORANGE_ACCENT),
]

for i, (title, items, color) in enumerate(tech_categories):
    left = Inches(1 + i * 3.05)
    top = Inches(2.1)
    add_card(slide, left, top, Inches(2.7), Inches(4.5))
    add_accent_bar(slide, left, top, Inches(2.7), Inches(0.04), color)
    add_text_box(slide, left + Inches(0.25), top + Inches(0.25), Inches(2.2), Inches(0.5),
                 title, font_size=18, color=color, bold=True)
    add_multiline_box(slide, left + Inches(0.25), top + Inches(0.9), Inches(2.2), Inches(3.2),
                      items, font_size=13, color=LIGHT_GRAY, line_spacing=1.8)

add_page_number(slide, 12, TOTAL)

# =====================================================================
# SLIDE 13: TEAM DIVISION
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
dark_bg(slide)
add_accent_bar(slide, Inches(0), Inches(0), prs.slide_width, Inches(0.04), ACCENT_CYAN)
add_subtitle(slide, '团队分工')

add_text_box(slide, Inches(1), Inches(0.9), Inches(11), Inches(0.8),
             '四人团队，全栈覆盖', font_size=34, color=WHITE, bold=True)

team = [
    ('\U0001f9e0  李佳骏', 'AI 交互与核心算法', ACCENT_CYAN,
     ['多智能体编排框架 (串行/并行/监督/路由)',
      '启发式交互逻辑与 prompt 注入机制',
      '指数衰减与 SM-2 复习算法演进',
      '多供应商大模型适配器']),
    ('⚙️  苏雨、唐韵哲', '后端业务与消息网关', ACCENT_GREEN,
     ['QQ Bot 适配：限流、心跳、公式渲染',
      '会话与预设管理后端逻辑',
      '自测题库生成与 XP 统计',
      '数据统计与学习周报导出']),
    ('\U0001f3a8  何予畅', '前端界面与可视化交互', ACCENT_PURPLE,
     ['Glassmorphism 毛玻璃双主题',
      '2D 力导向知识图谱可视化',
      'React Flow 画布节点与 AI 协写',
      '流式 Markdown 渲染与代码复制']),
    ('\U0001f527  李佳骏', '系统集成与质量保障', ORANGE_ACCENT,
     ['低代码拓扑编译器 (工作流→技能)',
      'SM-2 / 置信度 算法单元测试',
      'E2E 端到端功能测试',
      '多环境自适应对齐工具']),
]

for i, (name, role, color, tasks) in enumerate(team):
    left = Inches(1 + i * 3.05)
    top = Inches(2.1)
    add_card(slide, left, top, Inches(2.7), Inches(4.6))
    add_accent_bar(slide, left, top, Inches(2.7), Inches(0.04), color)
    add_text_box(slide, left + Inches(0.25), top + Inches(0.2), Inches(2.2), Inches(0.4),
                 name, font_size=18, color=color, bold=True)
    add_text_box(slide, left + Inches(0.25), top + Inches(0.65), Inches(2.2), Inches(0.35),
                 role, font_size=12, color=DARK_GRAY)
    add_multiline_box(slide, left + Inches(0.25), top + Inches(1.15), Inches(2.2), Inches(3.0),
                      tasks, font_size=12, color=LIGHT_GRAY, line_spacing=1.9)

add_text_box(slide, Inches(1), Inches(6.5), Inches(11.3), Inches(0.4),
             '* 四人共同承担代码开发工作，每人聚焦不同维度，协同推进项目',
             font_size=13, color=DARK_GRAY)

add_page_number(slide, 13, TOTAL)

# =====================================================================
# SLIDE 14: SUMMARY & VISION
# =====================================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
dark_bg(slide)
add_accent_bar(slide, Inches(0), Inches(0), prs.slide_width, Inches(0.06), ACCENT_CYAN)

add_text_box(slide, Inches(1), Inches(1.5), Inches(11.3), Inches(1.0),
             'Snapshot Pi', font_size=48, color=WHITE, bold=True, alignment=PP_ALIGN.CENTER)
add_text_box(slide, Inches(2), Inches(2.5), Inches(9.3), Inches(0.6),
             '不只是工具，更是陪伴成长的学习生态系统',
             font_size=22, color=ACCENT_CYAN, alignment=PP_ALIGN.CENTER)

add_accent_bar(slide, Inches(5), Inches(3.3), Inches(3.3), Inches(0.03), ACCENT_CYAN)

takeaways = [
    '\U0001f3af  启发式 AI 引导主动思考，而非直接给出答案',
    '\U0001f9e9  可视化工作流让 AI 技能编排变得简单直观',
    '\U0001f332  双轨遗忘曲线知识库确保知识“常青”不遗忘',
    '\U0001f4f1  QQ 个人助理实现随时随地的移动端学习闭环',
    '♾️  “一切皆 Skill”架构 + 双环演化 = 持续生长的系统',
]
add_multiline_box(slide, Inches(2.5), Inches(3.7), Inches(8.3), Inches(2.5),
                  takeaways, font_size=16, color=LIGHT_GRAY, line_spacing=1.8)

add_accent_bar(slide, Inches(4), Inches(6.2), Inches(5.3), Inches(0.03), ACCENT_CYAN)
add_text_box(slide, Inches(2), Inches(6.5), Inches(9.3), Inches(0.5),
             'Thank You ·  感谢聆听', font_size=20, color=DARK_GRAY,
             alignment=PP_ALIGN.CENTER)

add_page_number(slide, 14, TOTAL)

# -- Save --
output_path = './out/Snapshot_Pi_v2.pptx'
prs.save(output_path)
print(f'PPT saved to {output_path}')
print(f'Slides: {len(prs.slides)}')
