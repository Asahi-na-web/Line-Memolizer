import fitz
import re
import html
import unicodedata
import streamlit as st
st.set_page_config(page_title="台本暗記用")

PRE_CONTEXT = 5
script_text = ""
names_input = ""
st.markdown("""
<style>
@media (max-width: 640px) and (orientation: portrait) {

    /* 新しい台本で始める*/
    .st-key-new_script_button button {
        min-height: 40px !important;
        height: 40px !important;
    }

    /* 開始する*/
    .st-key-start_confirm button {
        min-height: 40px !important;
        height: 40px !important;
    }

}
</style>
""", unsafe_allow_html=True)
st.markdown("""
<style>
.stButton > button {
    min-height: 80px;
    font-size: 1.3rem;
}
</style>
""", unsafe_allow_html=True)
st.markdown("""
<style>
.st-key-context_box {
    background-color: #FAF8F2;
    border-radius: 8px;
}
</style>
""", unsafe_allow_html=True)
st.title("台本暗記", anchor=False)
if not st.session_state.get("started", False):
    TARGET_CHARACTER = st.text_input("キャラ名を入力:",autocomplete="off")

    input_method = st.radio(
        "台本の入力方法",
        ["直接入力", "テキストファイルをアップロード","pdfをアップロード"],
        horizontal=True
    )

    if input_method in ["テキストファイルをアップロード","pdfをアップロード"]:
        uploaded_file = st.file_uploader(
            "台本ファイル（.txt .pdf）を選択:",
            type=["txt","pdf"]
        )

        if uploaded_file is not None:
            file_bytes = uploaded_file.getvalue()

            if uploaded_file.name.lower().endswith(".pdf"):
                doc = fitz.open(stream=file_bytes, filetype="pdf")
                script_text = ""

                for page in doc:
                    script_text += page.get_text("text") + "\n"

                doc.close()

            else:
                try:
                    script_text = file_bytes.decode("utf-8-sig")
                except UnicodeDecodeError:
                    try:
                        script_text = file_bytes.decode("cp932")
                    except UnicodeDecodeError:
                        st.error("ファイルの文字コードを読み取れませんでした。")

        script_direction = "横書き"
        bracket_type = "あり"
        names = []      

    else:
        script_text = st.text_area(
            "台本を貼り付けて入力:",
            height=300
        )

    # ここから下には、現在使用している
    # 台本の向き・括弧の有無・人物名の入力処理を残す
    script_direction = st.radio(
        "台本の向き",
        ["横書き", "縦書き"],
        horizontal=True
    )

    if script_direction == "縦書き":
        bracket_type = st.radio(
            "セリフ括弧",
            ["あり", "なし"],
            horizontal=True
        )
    else:
        bracket_type = "あり"

    if script_direction == "縦書き":
        names_input = st.text_input(
            "縦書き台本の登場人物名（カンマ区切り）:",
            autocomplete="off",
            placeholder="例：アリスさん,ボブ君,Mr.チャーリー"
        )
    else:
        names_input = ""


def convert_script(text, names, add_bracket=False):
    text = unicodedata.normalize("NFKC", text)
    text = text.replace('\r\n', '\n').replace('\r', '\n')

    lines = text.split('\n')

    groups = []
    current = ""

    for line in lines:
        stripped = line.strip()

        if stripped:
            current += stripped
        else:
            if current:
                groups.append(current)
                current = ""
            else:
                groups.append("")

    if current:
        groups.append(current)

    result = []
    i = 0

    while i < len(groups):
        line = groups[i]

        if not line:
            i += 1
            continue

        if line in names:
            j = i + 1

            while j < len(groups) and not groups[j]:
                j += 1

            if j < len(groups):
                dialogue = f'「{groups[j]}」' if add_bracket else groups[j]
                result.append(f'{line}{dialogue}')
                i = j + 1
                continue

        result.append(line)
        i += 1

    return '\n'.join(result)


def parse_script_from_string(script_text):
    dialogues = []
    current_char = None
    current_lines = []

    pattern = re.compile(r'^(.+?)「(.*)$')

    def save_dialogue():
        if current_char is not None:
            line = "\n".join(current_lines).rstrip()

            if line.endswith("」"):
                line = line[:-1]

            dialogues.append({
                "character": current_char.strip(),
                "line": line
            })

    for line in script_text.splitlines():
        line = line.rstrip()

        match = pattern.match(line)

        if match:
            save_dialogue()
            current_char = match.group(1).strip()
            current_lines = [match.group(2)]

        else:
            if current_char is not None:
                current_lines.append(line)

    save_dialogue()

    return dialogues


def play_quiz(dialogues, target, pre_context):

    target_indices = [
        i for i, d in enumerate(dialogues)
        if d["character"] == target
        or d["character"] in ("一同", "全員")
    ]

    if not target_indices:
        st.error("対象キャラクターのセリフが見つかりません。")
        return

    state = st.session_state

    def show_question():

        idx = target_indices[state.question]
        start = max(0, idx - pre_context)

        st.markdown(
            f"**第 {state.question + 1} / {len(target_indices)} 問**"
        )
        with st.container(border=True, key="context_box"):
            st.subheader("【直前までのセリフ】")

            last_target_idx = None

            for i in range(start, idx):
                if dialogues[i]["character"] == target:
                    last_target_idx = i
        
            for i in range(start, idx):

                d = dialogues[i]

                character = html.escape(d["character"])
                line = html.escape(d["line"]).replace("\n", "<br>")

                text = f'{character}「{line}」'

                if i == last_target_idx:
                    st.markdown(
                        f'<div style="color:#D96868; font-weight:bold; '
                        f'border-left:4px solid #555555; '
                        f'padding:5px 10px; margin:8px 0;">'
                        f'{text}</div>',
                        unsafe_allow_html=True
                    )
                else:
                    st.markdown(
                        f'<div style="color:#333333; margin:8px 0;">'
                        f'{text}</div>',
                        unsafe_allow_html=True
                    )
                   
        st.markdown("**？？？（次のセリフ）**")

        if not state.answered:

            if st.button("答えを見る",use_container_width=True, type="secondary"):
                state.answered = True
                st.rerun()

        else:

            idx = target_indices[state.question]
            ans = dialogues[idx]

            character = html.escape(ans["character"])
            line = html.escape(ans["line"]).replace("\n", "<br>")

            st.markdown(
                f'<div style="margin-top:20px; padding:12px; '
                f'border:2px solid #FFFFFF; border-radius:8px;'
                f'background-color:#FAF8F2;'
                f'color:#333333;">'
                f'<h5>【答え】</h5>'
                f'<b>{character}「{line}」</b>'
                f'</div>',
                unsafe_allow_html=True
            )

            if state.question == len(target_indices) - 1:
                button_text = "終了"
            else:
                button_text = "次の問題"

            if st.button(button_text,use_container_width=True, type="secondary"):

                if state.question >= len(target_indices) - 1:
                    state.question = 0
                    state.answered = False
                    state.finished = True
                else:
                    state.question += 1
                    state.answered = False

                st.rerun()

    if state.get("finished", False):
        st.header("全問終了")
        st.write("以上")
        if st.button("一問目からやり直す", use_container_width=True, type="secondary"):
            state.question = 0
            state.answered = False
            state.finished = False
            st.rerun()

    else:
        show_question()
    # 新しい台本への切り替え
    col1, col2 = st.columns([2, 1])

    with col2:
        if not state.get("show_new_script_confirm", False):
            with st.container(key="new_script_button"):
                if st.button("新しい台本で始める", use_container_width=True, type="secondary"):
                    state.show_new_script_confirm = True
                    st.rerun()

    if state.get("show_new_script_confirm", False):
        st.caption("現在の進行状況はリセットされます。")
        st.warning("新しい台本で開始しますか？")

        btn1, btn2 = st.columns([1, 2])

        with btn1:
            with st.container(key="start_confirm"):
                if st.button("開始する", use_container_width=True):
                    state.started = False
                    state.show_new_script_confirm = False
                    st.rerun()

        with btn2:
            with st.container(key="cancel_confirm"):
                if st.button("キャンセル", use_container_width=True):
                    state.show_new_script_confirm = False
                    st.rerun()
# ===== 実行 =====

names = [name.strip() for name in names_input.split(",") if name.strip()]

converted_script = script_text

if script_text and script_direction == "縦書き":

    converted_script = convert_script(
        script_text,
        names,
        add_bracket=(bracket_type == "なし")
    )

    st.text_area(
        "変換後の横書き台本:",
        value=converted_script,
        height=300,
        disabled=True
    )

    st.download_button(
        label="変換後の台本を保存",
        data=converted_script.encode("utf-8"),
        file_name="converted_script.txt",
        mime="text/plain",
        type="secondary"
    )


# クイズ開始ボタンの表示条件を変更

if st.session_state.get("started", False) and "quiz_dialogues" not in st.session_state:
    st.session_state.started = False

if not st.session_state.get("started", False):

    if st.button("クイズを開始"):

        if not TARGET_CHARACTER.strip():
            st.error("キャラ名を入力してください。")

        elif not script_text.strip():
            st.error("台本を入力してください。")

        elif script_direction == "縦書き" and not names:
            st.error("縦書き台本の登場人物名を入力してください。")

        else:
            dialogues = parse_script_from_string(converted_script)

            target_indices = [
                i for i, d in enumerate(dialogues)
                if d["character"] == TARGET_CHARACTER
                or d["character"] in ("一同", "全員")
            ]

            if not target_indices:
                st.error("対象キャラクターのセリフが見つかりません。")

            else:
                st.session_state.question = 0
                st.session_state.answered = False
                st.session_state.finished = False
                st.session_state.started = True
                st.session_state.new_quiz_mode = False
                st.session_state.quiz_dialogues = dialogues
                st.session_state.quiz_target = TARGET_CHARACTER
                st.rerun()


if st.session_state.get("started", False):

    play_quiz(
        st.session_state.quiz_dialogues,
        st.session_state.quiz_target,
        PRE_CONTEXT
    )
