import flet as ft
import sqlite3
import math # 引入 math 模組用於計算總頁數

# --- 資料庫操作 (Database Operations) ---
# 定義資料庫檔案名稱
DATABASE_NAME = "members.db"

def connect_db():
    """連接到 SQLite 資料庫。如果資料庫不存在，它會被創建。"""
    conn = sqlite3.connect(DATABASE_NAME)
    # 設置 row_factory 為 sqlite3.Row，這樣可以透過欄位名稱而不是索引來訪問行數據
    conn.row_factory = sqlite3.Row
    return conn

def create_table():
    """如果資料表不存在，則創建 'members' 資料表。"""
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            dob TEXT, -- 生日以 YYYY-MM-DD 格式儲存
            email TEXT
        )
    ''')
    conn.commit()
    conn.close()

def insert_member(name, dob, email):
    """向資料庫插入一個新會員。"""
    conn = connect_db()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO members (name, dob, email) VALUES (?, ?, ?)", (name, dob, email))
        conn.commit()
        return cursor.lastrowid # 返回新插入行的ID
    except sqlite3.Error as e:
        print(f"新增資料時發生資料庫錯誤: {e}")
        conn.rollback() # 回滾事務以防錯誤
        return None
    finally:
        conn.close()

# 改變這裡：現在我們獲取特定範圍的會員數據
def get_paginated_members(offset, limit):
    """從資料庫中檢索分頁後的會員數據。"""
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, dob, email FROM members ORDER BY id DESC LIMIT ? OFFSET ?", (limit, offset))
    members = cursor.fetchall() # 獲取所有匹配的行
    conn.close()
    return members

def get_total_members_count():
    """獲取資料庫中會員的總數。"""
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM members")
    count = cursor.fetchone()[0] # 獲取計數結果
    conn.close()
    return count

def update_member_db(member_id, name, dob, email):
    """更新資料庫中現有會員的資訊。"""
    conn = connect_db()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE members SET name = ?, dob = ?, email = ? WHERE id = ?", (name, dob, email, member_id))
        conn.commit()
        return cursor.rowcount > 0 # 返回 True 如果有行被更新
    except sqlite3.Error as e:
        print(f"更新資料時發生資料庫錯誤: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

def delete_member_db(member_id):
    """從資料庫中刪除一個會員。"""
    conn = connect_db()
    cursor = conn = connect_db()
    try:
        cursor.execute("DELETE FROM members WHERE id = ?", (member_id,))
        conn.commit()
        return cursor.rowcount > 0 # 返回 True 如果有行被刪除
    except sqlite3.Error as e:
        print(f"刪除資料時發生資料庫錯誤: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

# --- Flet 應用程式 (Flet Application) ---
def main(page: ft.Page):
    """Flet 應用程式的主函數。"""
    page.title = "會員註冊 CRUD App"
    page.vertical_alignment = ft.CrossAxisAlignment.START # 內容從頂部開始排列
    page.window_width = 1200 # 調整視窗寬度
    page.window_height = 1200
    page.window_min_width = 1000 # 最小寬度
    page.window_min_height = 1100 # 最小高度也相應增加，防止縮小後被切斷
    page.spacing = 20 # 頁面內元件間距

    # 初始化資料庫表格 (如果不存在)
    create_table()

    # --- Flet 狀態變數用於分頁 ---
    # 使用 ft.Ref 來引用 Flet UI 元件，以便在不同函數中更新它們
    current_page_num = 1 # 當前頁碼，從 1 開始
    page_size = 10       # 每頁顯示的條目數

    page_info_text_ref = ft.Ref[ft.Text]() # 顯示 "頁碼 X / 總頁數 Y"
    prev_page_button_ref = ft.Ref[ft.IconButton]() # 上一頁按鈕
    next_page_button_ref = ft.Ref[ft.IconButton]() # 下一頁按鈕

    # --- 輸入欄位 (Input Fields) ---
    member_id_field = ft.TextField(
        label="會員 ID (自動生成/更新時顯示)",
        width=250,
        read_only=True, # ID 欄位只讀
        border_radius=5 # 圓角邊框
    )
    name_field = ft.TextField(
        label="姓名",
        width=250,
        hint_text="請輸入會員姓名",
        border_radius=5
    )
    dob_field = ft.TextField(
        label="生日 (YYYY-MM-DD)",
        width=250,
        hint_text="例如: 1990-01-01",
        border_radius=5
    )
    email_field = ft.TextField(
        label="Email",
        width=250,
        hint_text="例如: example@example.com",
        border_radius=5
    )

    # --- 資料表格 (Data Table) - 用於顯示會員列表 (即 CRUD - Print) ---
    member_data_table = ft.DataTable(
        expand=True, # 表格展開以填充可用空間
        columns=[
            ft.DataColumn(ft.Text("ID")),
            ft.DataColumn(ft.Text("姓名")),
            ft.DataColumn(ft.Text("生日")),
            ft.DataColumn(ft.Text("Email")),
            ft.DataColumn(ft.Text("操作")), # 包含編輯和刪除按鈕的列
        ],
        rows=[], # 初始化為空列表，稍後填充
        border=ft.border.all(1, ft.Colors.BLUE_GREY_200), # 表格邊框
        border_radius=ft.border_radius.all(10), # 表格圓角
        vertical_lines=ft.BorderSide(0.5, ft.Colors.BLUE_GREY_100), # 垂直分隔線
        horizontal_lines=ft.BorderSide(0.5, ft.Colors.BLUE_GREY_100), # 水平分隔線
        column_spacing=15, # 列間距
        heading_row_color=ft.Colors.BLUE_GREY_50, # 表頭背景色
        heading_row_height=40, # 表頭高度
        data_row_min_height=40 # 數據行最小高度
    )

    # --- 輔助函數 ---
    def show_snackbar(message, color=ft.Colors.GREEN_500):
        """顯示一個帶有訊息的 SnackBar (浮動提示)。"""
        page.show_snack_bar(
            ft.SnackBar(
                ft.Text(message),
                open=True,
                bgcolor=color,
                duration=3000 # 顯示時間
            )
        )
        page.update()

    def clear_form():
        """清除所有輸入欄位的內容。"""
        member_id_field.value = ""
        name_field.value = ""
        dob_field.value = ""
        email_field.value = ""
        name_field.focus() # 清空後將焦點設置回姓名欄位
        page.update()

    def fill_form_for_update(member_id, name, dob, email):
        """用選定會員的資料填充表單，以便進行更新。"""
        member_id_field.value = str(member_id)
        name_field.value = name
        dob_field.value = dob
        email_field.value = email
        name_field.focus() # 填充後將焦點設置回姓名欄位方便修改
        page.update()

    def update_member_table():
        """從資料庫獲取所有會員資料並刷新數據表格。 (即 CRUD - Read / Print)"""
        nonlocal current_page_num, page_size # 聲明這些變數不是局部變數，而是外部作用域的變數

        total_members = get_total_members_count()
        total_pages = math.ceil(total_members / page_size)

        # 確保當前頁碼在有效範圍內
        if current_page_num < 1 and total_members > 0:
            current_page_num = 1
        elif current_page_num > total_pages and total_pages > 0:
            current_page_num = total_pages
        elif total_members == 0:
            current_page_num = 0 # 如果沒有數據，頁碼顯示為 0

        offset = (current_page_num - 1) * page_size if current_page_num > 0 else 0
        members = get_paginated_members(offset, page_size) # 調用資料庫函數獲取分頁數據

        member_data_table.rows.clear() # 清空現有行

        if not members: # 如果沒有會員資料
            member_data_table.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text("沒有會員資料。", text_align=ft.TextAlign.CENTER, expand=True)),
                        ft.DataCell(ft.Text("")), ft.DataCell(ft.Text("")), ft.DataCell(ft.Text("")), ft.DataCell(ft.Text(""))
                        # 填充空的 DataCell 確保表格行數正確
                    ]
                )
            )
        else:
            for member in members:
                # 從 sqlite3.Row 對象中獲取數據
                member_id, name, dob, email = member["id"], member["name"], member["dob"], member["email"]
                member_data_table.rows.append(
                    ft.DataRow(
                        cells=[
                            ft.DataCell(ft.Text(str(member_id))),
                            ft.DataCell(ft.Text(name)),
                            ft.DataCell(ft.Text(dob)),
                            ft.DataCell(ft.Text(email)),
                            ft.DataCell(
                                ft.Row([
                                    ft.IconButton(
                                        icon=ft.Icons.EDIT,
                                        icon_color=ft.Colors.BLUE_ACCENT_700,
                                        tooltip="編輯此會員",
                                        # 使用 lambda 函數傳遞參數給 fill_form_for_update
                                        on_click=lambda e, mid=member_id, mname=name, mdob=dob, memail=email: fill_form_for_update(mid, mname, mdob, memail)
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.DELETE_FOREVER,
                                        icon_color=ft.Colors.RED_ACCENT_700,
                                        tooltip="刪除此會員",
                                        # 使用 lambda 函數傳遞參數給 delete_member_handler
                                        on_click=lambda e, mid=member_id: delete_member_handler(mid)
                                    )
                                ])
                            )
                        ]
                    )
                )

        # 更新分頁信息顯示和按鈕狀態
        if total_members == 0:
            page_info_text_ref.current.value = "無數據"
            prev_page_button_ref.current.disabled = True
            next_page_button_ref.current.disabled = True
        else:
            page_info_text_ref.current.value = f"頁碼 {current_page_num} / {total_pages}"
            prev_page_button_ref.current.disabled = (current_page_num <= 1)
            next_page_button_ref.current.disabled = (current_page_num >= total_pages)

        page.update() # 更新頁面以顯示最新數據和分頁控件狀態

    # --- 事件處理器 (Event Handlers for Buttons) ---
    def add_member_handler(e):
        """處理新增會員的操作 (CRUD - Create)。"""
        name = name_field.value.strip()
        dob = dob_field.value.strip()
        email = email_field.value.strip()

        if not name:
            show_snackbar("姓名不能為空！", ft.Colors.RED_500)
            return

        member_id = insert_member(name, dob, email) # 調用資料庫函數插入
        if member_id is not None:
            show_snackbar(f"會員 '{name}' 新增成功！(ID: {member_id})")
            clear_form() # 新增成功後清空表單
            nonlocal current_page_num
            current_page_num = 1 # 新增後通常回到第一頁
            update_member_table() # 刷新列表
        else:
            show_snackbar(f"新增會員失敗！", ft.Colors.RED_500)

    def update_member_handler(e):
        """處理更新現有會員的操作 (CRUD - Update)。"""
        member_id_val = member_id_field.value.strip() # 從只讀 ID 欄位獲取 ID
        name = name_field.value.strip()
        dob = dob_field.value.strip()
        email = email_field.value.strip()

        if not member_id_val:
            show_snackbar("請先從列表中選擇一個會員進行更新！", ft.Colors.ORANGE_500)
            return
        if not name:
            show_snackbar("姓名不能為空！", ft.Colors.RED_500)
            return

        try:
            member_id = int(member_id_val)
            if update_member_db(member_id, name, dob, email): # 調用資料庫函數更新
                show_snackbar(f"會員 ID: {member_id} 更新成功！")
                clear_form() # 更新成功後清空表單
                update_member_table() # 刷新列表
            else:
                show_snackbar(f"會員 ID: {member_id} 更新失敗，可能不存在。", ft.Colors.RED_500)
        except ValueError:
            show_snackbar("會員 ID 格式不正確。", ft.Colors.RED_500)
        except Exception as ex:
            show_snackbar(f"更新失敗: {ex}", ft.Colors.RED_500)

    def delete_member_handler(member_id_to_delete):
        """處理刪除會員的操作 (CRUD - Delete)。"""
        if delete_member_db(member_id_to_delete): # 調用資料庫函數刪除
            show_snackbar(f"會員 ID: {member_id_to_delete} 刪除成功！")
            clear_form() # 清空表單，以防刪除的是目前正在編輯的會員
            # 刪除後需要重新計算總頁數，並可能調整當前頁碼
            # 簡化處理：直接刷新當前頁，如果當前頁空了，update_member_table 會自動調整頁碼
            update_member_table()
        else:
            show_snackbar(f"會員 ID: {member_id_to_delete} 刪除失敗，可能不存在。", ft.Colors.RED_500)

    def refresh_table_handler(e):
        """處理重新整理會員列表的按鈕點擊事件。"""
        update_member_table()
        show_snackbar("會員列表已重新整理。")

    def clear_form_button_handler(e):
        """處理清空表單按鈕的點擊事件。"""
        clear_form()
        show_snackbar("表單已清空。")

    def go_to_prev_page(e):
        """處理上一頁按鈕點擊事件。"""
        nonlocal current_page_num
        if current_page_num > 1:
            current_page_num -= 1
            update_member_table()
            show_snackbar(f"已切換到第 {current_page_num} 頁。")

    def go_to_next_page(e):
        """處理下一頁按鈕點擊事件。"""
        nonlocal current_page_num
        total_members = get_total_members_count()
        total_pages = math.ceil(total_members / page_size)
        if current_page_num < total_pages:
            current_page_num += 1
            update_member_table()
            show_snackbar(f"已切換到第 {current_page_num} 頁。")

    # --- 應用程式佈局 (Layout of the application) ---
    page.add(
        ft.Container( # <--- 新增一個 ft.Container
            expand=True, # 讓 Container 也能擴展
            padding=ft.padding.all(20), # <--- 將 padding 放到 Container 上
            content=ft.Column( # <--- 將原來的 Column 放到 content 裡
                [
                    ft.Text("會員註冊與管理系統", size=30, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_GREY_900),
                    ft.Row(
                        [
                            # 左側欄 - 輸入和操作按鈕
                            ft.Column(
                                [
                                    ft.Text("會員資訊輸入", size=20, weight=ft.FontWeight.BOLD), # 更改為 BOLD
                                    member_id_field,
                                    name_field,
                                    dob_field,
                                    email_field,
                                    ft.Container(height=10), # 間隔
                                    ft.Row(
                                        [
                                            ft.ElevatedButton(
                                                "新增會員 (Create)",
                                                on_click=add_member_handler,
                                                icon=ft.Icons.PERSON_ADD_ALT_1, # 更改為 Icons
                                                tooltip="新增一位新會員",
                                                color=ft.Colors.WHITE,
                                                bgcolor=ft.Colors.BLUE_700
                                            ),
                                            ft.ElevatedButton(
                                                "更新會員 (Update)",
                                                on_click=update_member_handler,
                                                icon=ft.Icons.EDIT_NOTE, # 更改為 Icons
                                                tooltip="更新選中的會員資料",
                                                color=ft.Colors.WHITE,
                                                bgcolor=ft.Colors.ORANGE_700
                                            ),
                                        ],
                                        alignment=ft.MainAxisAlignment.START,
                                        spacing=10 # 按鈕間距
                                    ),
                                    ft.Row(
                                        [
                                            ft.OutlinedButton(
                                                "重新整理列表 (Read/Print)",
                                                on_click=refresh_table_handler,
                                                icon=ft.Icons.REFRESH, # 更改為 Icons
                                                tooltip="重新載入會員列表",
                                            ),
                                            ft.OutlinedButton(
                                                "清空表單",
                                                on_click=clear_form_button_handler,
                                                icon=ft.Icons.DELETE_SWEEP, # 更改為 Icons
                                                tooltip="清除所有輸入欄位",
                                            ),
                                        ],
                                        alignment=ft.MainAxisAlignment.START,
                                        spacing=10
                                    ),
                                ],
                                alignment=ft.MainAxisAlignment.START,
                                horizontal_alignment=ft.CrossAxisAlignment.START,
                                spacing=15,
                                width=400 # 調整寬度以避免按鈕被遮擋
                            ),
                            ft.VerticalDivider(width=1), # 垂直分隔線
                            # 右側欄 - 會員列表 (數據表格)
                            ft.Column(
                                [
                                    ft.Text("會員列表", size=20, weight=ft.FontWeight.BOLD), # 更改為 BOLD
                                    ft.Container(
                                        content=member_data_table, # <--- 直接將 DataTable 作為 content
                                        height=480, #設置為固定的 480 像素 (10行*40 + 40頭部 + 40內邊距/安全邊界)
                                        padding=10,
                                        border_radius=10,
                                        bgcolor=ft.Colors.WHITE, # 背景色
                                       # content=ft.SingleChildScrollView( 
                                       #     expand=True,
                                       #     child=member_data_table
                                       # )
                                    ),
                                    # --- 分頁控制區塊 ---
                                    ft.Row(
                                        [
                                            ft.IconButton(
                                                ref=prev_page_button_ref, # 引用按鈕
                                                icon=ft.Icons.ARROW_LEFT,
                                                on_click=go_to_prev_page,
                                                tooltip="上一頁",
                                                disabled=True # 初始禁用
                                            ),
                                            ft.Text(ref=page_info_text_ref, value="頁碼 0 / 0"), # 引用文本
                                            ft.IconButton(
                                                ref=next_page_button_ref, # 引用按鈕
                                                icon=ft.Icons.ARROW_RIGHT,
                                                on_click=go_to_next_page,
                                                tooltip="下一頁",
                                                disabled=True # 初始禁用
                                            ),
                                        ],
                                        alignment=ft.MainAxisAlignment.CENTER, # 分頁控制按鈕居中
                                        spacing=10
                                    )
                                ],
                                expand=True, # <--- 這裡必須是 True
                                horizontal_alignment=ft.CrossAxisAlignment.START,
                                spacing=15
                            ),
                        ],
                        expand=True,
                        alignment=ft.MainAxisAlignment.START, # 這裡從 CENTER 改為 START，讓會員列表向右移
                        vertical_alignment=ft.CrossAxisAlignment.START
                    )
                ],
                expand=True, # <--- 讓 Container 擴展
                horizontal_alignment=ft.CrossAxisAlignment.START,
                # 這裡的 Column 就沒有 padding 參數了
            )
        )
    )

    # 應用程式啟動時，首次載入會員資料並顯示在表格中
    update_member_table()

# 運行 Flet 應用程式
if __name__ == "__main__":
    ft.app(target=main)
