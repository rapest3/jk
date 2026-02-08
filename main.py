import tkinter as tk
from tkinter import ttk, messagebox
import random
from question_bank import question_bank_judge, question_bank_choice
import os
import sys
from PIL import Image, ImageTk
import re

# -------------------------- 样式常量 --------------------------
BACKGROUND_COLOR = "#f0f5f9"
TEXT_COLOR = "#2c3e50"
CORRECT_COLOR = "#27ae60"
ERROR_COLOR = "#e74c3c"
QUESTION_FONT = ("微软雅黑", 14, "bold")
TIP_FONT = ("微软雅黑", 12)
LIST_FONT = ("微软雅黑", 10)

# -------------------------- 图片目录/命名配置【无下划线image1/2/3，分文件夹】 --------------------------
JUDGE_IMG_DIR = "judge_images"    # 判断题：image1.png、image2.png...（原题库带图题顺序）
CHOICE_IMG_DIR = "choice_images"  # 选择题：image1.png、image2.png...（原题库带图题顺序）
IMG_FORMAT = "png"                # 图片格式，jpg直接改这里
IMG_PREFIX = "image"              # 统一无下划线前缀

class DriverExamApp:
    def __init__(self, root):
        self.root = root
        self.root.title("驾照理论答题软件")
        self.root.geometry("1000x650")  # 加宽窗口适配题目列表
        self.root.configure(bg=BACKGROUND_COLOR)
        
        # 核心答题数据
        self.current_question_index = 0
        self.correct_count = 0
        self.all_questions = []  # 抽样后的总题库（先判断后选择）
        self.user_answers = []
        self.countdown_id = None
        self.var = None
        self.question_states = []  # 作答状态：[{is_answered, user_ans, is_correct, correct_ans_text}]
        self.exam_ended = False    # 答题结束标志位

        # 适配PyInstaller打包路径（核心：解决打包后图片缺失）
        if getattr(sys, 'frozen', False):
            self.resource_base = sys._MEIPASS
        else:
            self.resource_base = os.path.dirname(os.path.abspath(__file__))

        # 带图题标识
        self.has_img_flag = "【含图片】"

        # 预处理原题库带图题
        self.pre_judge_img_questions = [q for q in question_bank_judge if self.has_img_flag in q["question"]]
        self.pre_choice_img_questions = [q for q in question_bank_choice if self.has_img_flag in q["question"]]
        self.print_img_question_statistics()

        # 创建界面（含题目列表）
        self.create_all_widgets()
        # 自动创建图片文件夹
        self.init_img_dirs()
        # 生成第一套题目
        self.generate_new_exam()
        # 显示第一道题
        self.show_question()

    def print_img_question_statistics(self):
        """打印带图题统计"""
        print("="*60)
        print("📊 抽样前原题库带图题统计（固定不变，用于图片命名！）")
        print(f"判断题带图题总数：{len(self.pre_judge_img_questions)} 道")
        print(f"选择题带图题总数：{len(self.pre_choice_img_questions)} 道")
        print(f"👉 判断题图片：{JUDGE_IMG_DIR}/{IMG_PREFIX}N.{IMG_FORMAT}  例：image1.png、image2.png")
        print(f"👉 选择题图片：{CHOICE_IMG_DIR}/{IMG_PREFIX}N.{IMG_FORMAT}  例：image1.png、image2.png")
        print("="*60)

    def init_img_dirs(self):
        """自动创建图片文件夹"""
        for dir_path in [JUDGE_IMG_DIR, CHOICE_IMG_DIR]:
            full_path = os.path.join(self.resource_base, dir_path)
            if not os.path.exists(full_path):
                os.makedirs(full_path)
                print(f"✅ 自动创建文件夹：{full_path}")

    def generate_new_exam(self):
        """生成新的一套题目（重置所有状态）"""
        # 抽题配置
        judge_num = 1   # 判断题数量
        choice_num = 60 # 选择题数量
        select_judge = random.sample(question_bank_judge, min(judge_num, len(question_bank_judge)))
        select_choice = random.sample(question_bank_choice, min(choice_num, len(question_bank_choice)))
        self.all_questions = select_judge + select_choice
        
        # 重置答题状态
        self.current_question_index = 0
        self.correct_count = 0
        self.exam_ended = False
        self.user_answers = [""] * len(self.all_questions)
        self.question_states = [
            {"is_answered": False, "user_ans": "", "is_correct": False, "correct_ans_text": ""}
            for _ in range(len(self.all_questions))
        ]
        
        # 更新题目列表
        self.update_question_list()
        print(f"\n✅ 新题生成完成：{len(select_judge)}判断 + {len(select_choice)}选择 = 总{len(self.all_questions)}题")

    def create_all_widgets(self):
        """创建界面（左侧列表+右侧答题区）"""
        # 主框架
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # -------------------------- 左侧题目列表 --------------------------
        list_frame = ttk.LabelFrame(main_frame, text="题目列表")
        list_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=False, padx=5, pady=5)

        # 列表控件
        self.question_listbox = tk.Listbox(
            list_frame, font=LIST_FONT, width=30, height=30, 
            selectmode=tk.SINGLE, bg="white", bd=1
        )
        self.question_listbox.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        # 列表点击事件：跳转到对应题目
        self.question_listbox.bind('<<ListboxSelect>>', self.on_list_select)

        # -------------------------- 右侧答题区 --------------------------
        answer_frame = ttk.Frame(main_frame)
        answer_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 题目标签
        self.question_label = tk.Label(
            answer_frame, text="", font=QUESTION_FONT, bg=BACKGROUND_COLOR, fg=TEXT_COLOR, wraplength=700
        )
        self.question_label.pack(pady=10)

        # 图片标签
        self.image_label = tk.Label(answer_frame, bg=BACKGROUND_COLOR)
        self.image_label.pack(pady=5)

        # 对错提示标签
        self.tip_label = tk.Label(
            answer_frame, text="", font=TIP_FONT, bg=BACKGROUND_COLOR, wraplength=700
        )
        self.tip_label.pack(pady=5)

        # 选项框架
        self.option_frame = ttk.Frame(answer_frame)
        self.option_frame.pack(pady=10, fill=tk.X, padx=50)

        # 按钮框架（移除提交按钮，仅保留重新开始/上一题/下一题）
        btn_frame = ttk.Frame(answer_frame)
        btn_frame.pack(pady=20)

        self.reset_btn = ttk.Button(btn_frame, text="重新生成题目", command=self.generate_new_exam)
        self.reset_btn.pack(side=tk.LEFT, padx=20)

        self.prev_btn = ttk.Button(btn_frame, text="上一题", command=self.prev_question, state=tk.DISABLED)
        self.prev_btn.pack(side=tk.RIGHT, padx=10)

        self.next_btn = ttk.Button(btn_frame, text="下一题", command=self.next_question)
        self.next_btn.pack(side=tk.RIGHT, padx=10)

    def update_question_list(self):
        """更新题目列表（显示题号+答题状态）"""
        self.question_listbox.delete(0, tk.END)
        for idx, state in enumerate(self.question_states):
            # 基础显示文本
            display_text = f"第{idx+1}题"
            
            # 已答题：显示答案+对错
            if state["is_answered"]:
                ans_text = state["user_ans"]
                if state["is_correct"]:
                    display_text += f" ✅ 答案：{ans_text}"
                else:
                    display_text += f" ❌ 答案：{ans_text}（正确：{state['correct_ans_text'][-1]}）"
            
            self.question_listbox.insert(tk.END, display_text)
            
            # 高亮当前题目
            if idx == self.current_question_index:
                self.question_listbox.itemconfig(idx, bg="#e8f4fd")

    def on_list_select(self, event):
        """列表点击事件：跳转到选中的题目"""
        if self.exam_ended:
            return
        selection = self.question_listbox.curselection()
        if selection:
            target_idx = selection[0]
            # 先保存当前题的答案（如果有选择）
            self.save_current_answer()
            # 跳转到目标题目
            self.current_question_index = target_idx
            self.show_question()

    def save_current_answer(self):
        """保存当前题的答案（不判断对错）"""
        if self.var is None:
            return
        current_idx = self.current_question_index
        if 0 <= current_idx < len(self.all_questions):
            user_ans = self.var.get()
            if user_ans:
                self.user_answers[current_idx] = user_ans
                self.question_states[current_idx]["user_ans"] = user_ans

    def judge_answer(self, question, user_ans):
        """判断答案对错"""
        if question in question_bank_judge:
            correct_ans = "对" if question["answer"] else "错"
            is_correct = (user_ans == correct_ans)
            return is_correct, correct_ans, f"正确答案：{correct_ans}"
        else:
            correct_ans = question["answer"]
            correct_ans_text = [opt for opt in question["options"] if opt[0] == correct_ans][0]
            is_correct = (user_ans == correct_ans)
            return is_correct, correct_ans, correct_ans_text

    def next_question(self):
        """下一题：自动判断上一题对错"""
        if self.exam_ended:
            return
        
        current_idx = self.current_question_index
        # 1. 保存并判断当前题答案（如果已选）
        if self.var is not None:
            user_ans = self.var.get()
            if user_ans:
                # 保存答案
                self.user_answers[current_idx] = user_ans
                # 判断对错
                is_correct, correct_ans, correct_ans_text = self.judge_answer(
                    self.all_questions[current_idx], user_ans
                )
                # 更新状态
                self.question_states[current_idx] = {
                    "is_answered": True,
                    "user_ans": user_ans,
                    "is_correct": is_correct,
                    "correct_ans_text": correct_ans_text
                }
                # 更新总分
                if is_correct and not self.question_states[current_idx]["is_correct"]:
                    self.correct_count += 1
                elif not is_correct and self.question_states[current_idx]["is_correct"]:
                    self.correct_count -= 1

        # 2. 检查是否是最后一题
        if current_idx == len(self.all_questions) - 1:
            self.show_result()
            return

        # 3. 跳转到下一题
        self.current_question_index += 1
        self.show_question()

    def prev_question(self):
        """上一题"""
        if self.exam_ended or self.current_question_index <= 0:
            return
        # 保存当前题答案
        self.save_current_answer()
        # 跳转到上一题
        self.current_question_index -= 1
        self.show_question()

    def show_question(self):
        """显示当前题目"""
        if self.current_question_index >= len(self.all_questions):
            self.show_result()
            return
        
        # 重置界面
        self.hide_image()
        self.clear_options()
        current_idx = self.current_question_index
        current_q = self.all_questions[current_idx]
        current_state = self.question_states[current_idx]
        raw_q_text = current_q["question"]

        # 处理题目文本
        q_text_no_ori = re.sub(r'^\d+． ', '', raw_q_text)
        q_text_clean = q_text_no_ori.replace(self.has_img_flag, "")
        self.question_label.config(text=f"{current_idx+1}． {q_text_clean}")

        # 加载图片
        if self.has_img_flag in raw_q_text:
            self.load_matched_image(current_q)

        # 显示选项
        if current_q in question_bank_judge:
            self.create_judge_options()
        else:
            self.create_choice_options(current_q["options"])

        # 恢复已选答案
        if current_state["user_ans"]:
            self.var.set(current_state["user_ans"])
            # 显示对错提示
            if current_state["is_answered"]:
                tip_text = "✅ 回答正确！" if current_state["is_correct"] else f"❌ 回答错误！{current_state['correct_ans_text']}"
                self.tip_label.config(text=tip_text, fg=CORRECT_COLOR if current_state["is_correct"] else ERROR_COLOR)
            else:
                self.tip_label.config(text="", fg=TEXT_COLOR)
        else:
            self.tip_label.config(text="", fg=TEXT_COLOR)

        # 更新按钮状态
        self.prev_btn.config(state=tk.NORMAL if current_idx > 0 else tk.DISABLED)
        self.next_btn.config(state=tk.NORMAL if not self.exam_ended else tk.DISABLED)
        
        # 更新题目列表
        self.update_question_list()

    def load_matched_image(self, current_q):
        """加载匹配图片（适配打包路径）"""
        try:
            if current_q in self.pre_judge_img_questions:
                img_index_in_raw = self.pre_judge_img_questions.index(current_q)
                img_seq = img_index_in_raw + 1
                img_path = os.path.join(self.resource_base, JUDGE_IMG_DIR, f"{IMG_PREFIX}{img_seq}.{IMG_FORMAT}")
            else:
                img_index_in_raw = self.pre_choice_img_questions.index(current_q)
                img_seq = img_index_in_raw + 1
                img_path = os.path.join(self.resource_base, CHOICE_IMG_DIR, f"{IMG_PREFIX}{img_seq}.{IMG_FORMAT}")

            if not os.path.exists(img_path):
                self.image_label.config(text=f"⚠ 图片缺失：{os.path.basename(img_path)}")
                self.image_label.pack(pady=5)
                return

            # 加载图片
            image = Image.open(img_path)
            image = image.resize((450, 300), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(image)
            self.image_label.config(image=photo)
            self.image_label.photo = photo
            self.image_label.pack(pady=5)

        except Exception as e:
            error_msg = f"⚠ 图片加载失败：{str(e)[:20]}"
            self.image_label.config(text=error_msg)
            self.image_label.pack(pady=5)
            print(f"❌ 图片加载错误：{e}")

    # -------------------------- 基础功能函数 --------------------------
    def hide_image(self):
        self.image_label.pack_forget()

    def create_judge_options(self):
        self.var = tk.StringVar()
        # 恢复已选答案
        current_ans = self.question_states[self.current_question_index]["user_ans"]
        if current_ans:
            self.var.set(current_ans)
        # 创建选项
        for opt in ["对", "错"]:
            ttk.Radiobutton(self.option_frame, text=opt, variable=self.var, value=opt).pack(side=tk.LEFT, padx=50, pady=5)

    def create_choice_options(self, options):
        self.var = tk.StringVar()
        # 恢复已选答案
        current_ans = self.question_states[self.current_question_index]["user_ans"]
        if current_ans:
            self.var.set(current_ans)
        # 创建选项
        for opt in options:
            ttk.Radiobutton(self.option_frame, text=opt, variable=self.var, value=opt[0]).pack(side=tk.TOP, anchor=tk.W, pady=4, padx=20)

    def clear_options(self):
        for widget in self.option_frame.winfo_children():
            widget.destroy()

    def show_result(self):
        """显示成绩（自定义对话框：重新答题/查看错题）"""
        self.exam_ended = True
        # 计算成绩
        total = len(self.all_questions)
        answered_count = sum(1 for s in self.question_states if s["is_answered"])
        unanswer_count = total - answered_count
        wrong_count = sum(1 for s in self.question_states if s["is_answered"] and not s["is_correct"])
        self.correct_count = answered_count - wrong_count
        score = (self.correct_count / total) * 100 if total > 0 else 0

        # 自定义结果对话框
        result_win = tk.Toplevel(self.root)
        result_win.title("考试结果")
        result_win.geometry("400x300")
        result_win.resizable(False, False)
        result_win.transient(self.root)
        result_win.grab_set()

        # 结果文本
        result_text = (
            f"🎉 答题结束！\n\n"
            f"总题数：{total}道\n"
            f"已答题：{answered_count}道 | 未答题：{unanswer_count}道\n"
            f"正确：{self.correct_count}道 | 错误：{wrong_count}道\n"
            f"最终得分：{score:.1f}分\n\n"
            f"{'恭喜通过！' if score >= 90 else '未通过，请继续练习！'}"
        )
        tk.Label(result_win, text=result_text, font=TIP_FONT, justify=tk.CENTER).pack(pady=20)

        # 按钮框架
        btn_frame = ttk.Frame(result_win)
        btn_frame.pack(pady=20)

        # A：重新生成题目
        ttk.Button(
            btn_frame, text="重新生成一套题", 
            command=lambda: [result_win.destroy(), self.generate_new_exam()]
        ).pack(side=tk.LEFT, padx=20)

        # B：查看错题
        ttk.Button(
            btn_frame, text="查看错题",
            command=lambda: [result_win.destroy(), self.show_wrong_questions()]
        ).pack(side=tk.RIGHT, padx=20)

        # 禁用答题区按钮
        self.prev_btn.config(state=tk.DISABLED)
        self.next_btn.config(state=tk.DISABLED)

    def show_wrong_questions(self):
        """查看错题：跳转到第一个错题"""
        # 找到所有错题索引
        wrong_indices = [idx for idx, s in enumerate(self.question_states) if s["is_answered"] and not s["is_correct"]]
        
        if not wrong_indices:
            messagebox.showinfo("提示", "恭喜！暂无错题～")
            self.generate_new_exam()
            return
        
        # 跳转到第一个错题
        self.current_question_index = wrong_indices[0]
        self.exam_ended = False  # 重新启用答题功能
        self.next_btn.config(state=tk.NORMAL)
        self.show_question()
        # 高亮错题
        self.question_listbox.itemconfig(self.current_question_index, bg="#ffebee")
        messagebox.showinfo("提示", f"共找到{len(wrong_indices)}道错题，已跳转到第一题～")

if __name__ == "__main__":
    root = tk.Tk()
    app = DriverExamApp(root)
    root.mainloop()