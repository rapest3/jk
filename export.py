import re
from question_bank import question_bank_choice

HAS_IMG_FLAG = "【含图片】"

def get_original_serial(q_text):
    match = re.search(r'^\d+', q_text.strip())
    return match.group() if match else "无序号"

def export_choice_img_order():
    choice_img_questions = [q for q in question_bank_choice if HAS_IMG_FLAG in q["question"]]
    
    with open("原题库选择题带图题顺序详情.txt", "w", encoding="utf-8") as f:
        f.write("===== 选择题带图题顺序详情（图片命名依据）=====\n")
        f.write("格式：原题库第N个 → image_N.png → 原序号 → 题目\n")
        f.write("============================================\n\n")

        for idx, q in enumerate(choice_img_questions, 1):
            q_text = q["question"]
            ori_serial = get_original_serial(q_text)
            clean_q = q_text.replace(HAS_IMG_FLAG, "").strip()
            f.write(f"【第{idx}个】→ image_{idx}.png\n")
            f.write(f"原序号：{ori_serial}\n")
            f.write(f"题目：{clean_q}\n")
            f.write("-"*40 + "\n\n")

    print(f"导出完成！共{len(choice_img_questions)}道带图题，文件已保存")

if __name__ == "__main__":
    export_choice_img_order()