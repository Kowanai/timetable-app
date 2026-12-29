import streamlit as st
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
import json
import os
import io
import random

@st.cache_resource
def get_sheet():
    creds = Credentials.from_service_account_info(
        st.secrets["gcp_service_account"],
        scopes=["https://www.googleapis.com/auth/spreadsheets",
               "https://www.googleapis.com/auth/drive"]
    )
    client = gspread.authorize(creds)
    return client.open("Timetable Data").sheet1

# SETUP
st.set_page_config(page_title="Timetable Generator", layout="wide")
st.title("📅 Timetable Generator")
if st.session_state.get("logged_in") != True:
    pwd = st.text_input("Password", type="password")
    if st.button("Login"):
        if pwd == st.secrets["APP_PASSWORD"]:
            st.session_state.logged_in = True
            st.rerun()
        else:
            st.error("Wrong password")
    st.stop()

days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
times = ["9-11", "11-1", "2-4"]
slots = [f"{d} {t}" for d in days for t in times]

Morning_times = ["9-11", "11-1"]
Afternoon_times = ["2-4"]

#split slots into morning and afternoon
def ordered_slots(subject, attempt): 
    morning = [s for s in slots if s.split()[1] in Morning_times]
    afternoon = [s for s in slots if s.split()[1] in Afternoon_times]

    #sorting Maths
    if subject in ("Maths", "Mathematics"):
        preferred_time = "9-11" if attempt % 2 == 0 else "11-1"
    else:
        preferred_time = "11-1" if attempt % 2 == 0 else "9-11"
    
    #rotate morning list
    shift = attempt % len(morning)
    morning_rotated = morning[shift:] + morning[:shift]

    morning_sorted = sorted(morning_rotated, key=lambda s: 0 if s.split()[1] == preferred_time else 1)

    return morning_sorted + afternoon


MAX_PER_TEACHER_PER_SLOT = 5
ALL_SUBJECTS = ["Maths", "English", "Physics", "Chemistry", "Biology", "History", "Economics", 
                "Combined Science", "Computer Science", "Travel and Tourism",  "Geography", "ICT", "English Literature", "Religious Education",
                "Business Studies", "Accounts"]
DATA_FILE = "data.json"

def save_data():
    data = {"teachers": st.session_state.teachers, "students": st.session_state.students}
    get_sheet().update_acell("A1", json.dumps(data))
    

def load_data():
    text = get_sheet().acell("A1").value
    if text:
        data = json.loads(text)
        st.session_state.teachers = data.get("teachers", [])
        st.session_state.students = data.get("students", [])
        return True
    return False

# Starting data - only used if no saved file exists
if "teachers" not in st.session_state:
    if load_data():
        pass
    else:
        
        st.session_state.teachers = [
            {"Teacher": "Teacher 1", "Subjects": ["Maths", "Physics"], "Availability": slots.copy()},
            {"Teacher": "Teacher 2", "Subjects": ["English", "Maths"], "Availability": slots.copy()},
        ]
        st.session_state.students = [
            {"Name": "Student 1", "Level": "IGCSE NOV 2026", "Subjects": {"Maths": 3, "English": 1}},
        ]


# SIDEBAR - Add Teacher / Student / Save

st.sidebar.header("Add Data")

with st.sidebar.expander("➕ Add Teacher", expanded=False):
    t_name = st.text_input("Teacher name", placeholder="Teacher 1", key="t_name")
    t_subjects = st.multiselect("Subjects they teach", ALL_SUBJECTS, key="t_subj")
    t_avail = st.multiselect("Available slots", slots, default=slots, key="t_avail")
    if st.button("Add Teacher"):
        if t_name and t_subjects:
            st.session_state.teachers.append({"Teacher": t_name, "Subjects": t_subjects, "Availability": t_avail})
            save_data()
            st.success(f"Added {t_name}")
        else:
            st.error("Fill name + at least 1 subject")

with st.sidebar.expander("➕ Add Student", expanded=False):
    s_name = st.text_input("Student name", placeholder="Student 1", key="s_name")
    s_level = st.selectbox("Level", ["IGCSE NOV", "IGCSE JUN", "AS NOV", "AS JUN", "LOWER SEC NOV", "A2 NOV", "A2 JUN"], key="s_level")
    s_level_custom = st.text_input("Or type custom level", placeholder="e.g. AS JUNE 2027", key="s_level_custom")
    s_avail = st.multiselect("When can this student come?", slots, default=[s for s in slots if not s.startswith("Sat")], key="s_avail")
    s_subjects_chosen = st.multiselect("Subjects-tick all they do", ALL_SUBJECTS, key="s_chosen")
    s_numbers = {}
    for subj in s_subjects_chosen:
        s_numbers[subj] = st.number_input(f"{subj}-Sessions / week", 1, 5, 2, key=f"n_new_{subj}")
    if st.button("Add Student"):
        final_level = s_level_custom if s_level_custom else s_level
        subjects = s_numbers
        if s_name and subjects:
            st.session_state.students.append({"Name": s_name, "Level": final_level, "Subjects": subjects, "Availability": s_avail})
            save_data()
            st.success(f"Added {s_name}")
        else:
            st.error("Fill name + at least 1 subject")

st.sidebar.divider()
st.sidebar.header("💾 Save / Load")
if st.sidebar.button("💾 Save All", type="primary"):
    save_data()
    st.sidebar.success(f"Saved! {len(st.session_state.teachers)} teachers, {len(st.session_state.students)} students")
if st.sidebar.button("📂 Load Saved"):
    load_data()
    st.sidebar.success("Loaded!")
    st.rerun()


# MAIN - Teachers list with Delete + Edit Availability

st.subheader("Teachers")
for i, t in enumerate(st.session_state.teachers):
    c1, c2, c3, c4 = st.columns([2, 3, 2, 1])
    c1.write(f"**{t['Teacher']}**")
    c2.write(", ".join(t["Subjects"]))
    c3.write(f"{len(t.get('Availability', slots))} slots available")
    if c4.button("🗑️", key=f"del_t_{i}"):
        st.session_state.teachers.pop(i)
        save_data()
        st.rerun()

with st.expander("✏️ Edit Teacher — change what subjects they teach"):
    if st.session_state.teachers:
        teacher_to_edit2 = st.selectbox("Choose teacher to edit", [t["Teacher"] for t in st.session_state.teachers], key="edit_teacher2")
        idx2 = [t["Teacher"] for t in st.session_state.teachers].index(teacher_to_edit2)
        current_subjects = st.session_state.teachers[idx2].get("Subjects", [])
        new_subjects = st.multiselect("Subjects they teach now", ALL_SUBJECTS, default=current_subjects, key="edit_teacher_subjects")
        if st.button("Save Teacher Subjects"):
            st.session_state.teachers[idx2]["Subjects"] = new_subjects
            save_data()
            st.success(f"Saved for {teacher_to_edit2}")
            st.rerun()

with st.expander("✏️ Edit Teacher Availability — e.g. Mr Dube not available Fri 2-4"):
    if st.session_state.teachers:
        teacher_to_edit = st.selectbox("Choose teacher", [t["Teacher"] for t in st.session_state.teachers], key="edit_teacher")
        idx = [t["Teacher"] for t in st.session_state.teachers].index(teacher_to_edit)
        current = st.session_state.teachers[idx].get("Availability", slots)
        new_avail = st.multiselect("Tick only the slots they ARE available", slots, default=current, key="edit_avail")
        if st.button("Save Availability"):
            st.session_state.teachers[idx]["Availability"] = new_avail
            save_data()
            st.success(f"Saved for {teacher_to_edit}: {len(new_avail)} slots")
    else:
        st.write("No teachers yet.")


# MAIN - Students list with Delete

st.subheader("Students")
for i, s in enumerate(st.session_state.students):
    c1, c2, c3 = st.columns([2, 4, 1])
    c1.write(f"**{s['Name']}** — {s['Level']}")
    c2.write(", ".join([f"{k} x{v}" for k, v in s["Subjects"].items()]))
    if c3.button("🗑️", key=f"del_s_{i}"):
        st.session_state.students.pop(i)
        save_data()
        st.rerun()

if st.button("Clear All Students"):
    st.session_state.students = []
    save_data()
    st.rerun()

with st.expander("✏️ Edit Student — drop a subject or change sessions"):
    if st.session_state.students:
        student_to_edit = st.selectbox("Choose student to edit", [s["Name"] for s in st.session_state.students], key="edit_student")
        s_idx = [s["Name"] for s in st.session_state.students].index(student_to_edit)
        current = st.session_state.students[s_idx]
        st.write(f"Now: {current['Subjects']}")
        st.write("Set to 0 to DROP that subject. Set to 1-5 to keep/change it.")
        new_subjects_dict = {}
        for subj in ALL_SUBJECTS:
            # Show current number, or 0 if they don't do it
            old_num = current["Subjects"].get(subj, 0)
            new_num = st.number_input(f"{subj} — sessions / week", 0, 5, old_num, key=f"edit_s_{subj}_{s_idx}")
            if new_num > 0:
                new_subjects_dict[subj] = new_num
        if st.button("Save Student Subjects"):
            st.session_state.students[s_idx]["Subjects"] = new_subjects_dict
            save_data()
            st.success(f"Saved for {student_to_edit}: {new_subjects_dict}")
            st.rerun()



# GENERATE TIMETABLE

def generate():
    teachers_df = pd.DataFrame([
        {"Teacher": t["Teacher"], "Subjects": t["Subjects"], "Availability": t.get("Availability", slots)}
        for t in st.session_state.teachers
    ])
    students = st.session_state.students
    occupancy, pair_teacher, student_busy_slots, student_subject_days, timetable = {}, {}, {}, {}, []

    def teacher_load(teacher, slot):
        return len(occupancy.get((teacher, slot), []))
    def teacher_total_load(teacher):
        return sum(len(v) for (t, s), v in occupancy.items() if t == teacher)

#Student placement, hardest student to place is placed first
    for s in sorted(students, key=lambda x: len(x["Subjects"]), reverse=True):
        name = s["Name"]
        student_busy_slots[name] = []
        student_subject_days[name] = []
        subjects_in_order = sorted(
            s["Subjects"].items(),
            key=lambda kv: 0 if kv[0] in ("Maths", "Mathematics") else 1
        )
        for subj, how_many in subjects_in_order:      
            if (name, subj) not in pair_teacher:
                candidates = [(teacher_total_load(t["Teacher"]), t["Teacher"])
                              for _, t in teachers_df.iterrows() if subj in t["Subjects"]]
                candidates.sort()
                pair_teacher[(name, subj)] = candidates[0][1] if candidates else None
            teacher = pair_teacher[(name, subj)]
            placed_count = 0
            day_num = {"Mon": 0, "Tue": 1, "Wed": 2, "Thu": 3, "Fri": 4, "Sat": 5}
            for _ in range(how_many):
                placed = False
                base_order = ordered_slots(subj, placed_count)
                if subj not in ("Maths", "Mathematics"):
                    random.shuffle(base_order)
                    base_order = sorted(base_order, key=lambda x: 0 if x.split()[1] in ("9-11", "11-1") else 1)
                tries = ["gap", "no gap"] if how_many < 4 else ["no gap"]
                for try_type in tries:
                    if placed:
                        break
                    for slot in base_order:
                        day = slot.split()[0]
                        student_avail = s.get("Availability", [x for x in slots if not x.startswith("Sat")])
                        if slot not in student_avail:
                            continue
                        if slot in student_busy_slots[name]:
                            continue
                        if (subj, day) in student_subject_days[name]:
                            continue
                        if try_type == "gap":
                            used_days = [d for (su, d) in student_subject_days[name] if su == subj]
                            if any(abs(day_num[day] - day_num[ud]) == 1 for ud in used_days):
                                continue
                        if teacher is None:
                            continue
                        if teacher_load(teacher, slot) >= MAX_PER_TEACHER_PER_SLOT:
                            continue
                        t_row = teachers_df[teachers_df["Teacher"] == teacher].iloc[0]
                        if slot not in t_row["Availability"]:
                            continue
                        occupancy.setdefault((teacher, slot), []).append((name, subj))
                        student_busy_slots[name].append(slot)
                        student_subject_days[name].append((subj, day))
                        timetable.append({"Student": name, "Subject": subj, "Teacher": teacher, "Slot": slot, "Status": "Placed"})
                        placed = True
                        placed_count += 1
                        break
                if not placed:
                    timetable.append({"Student": name, "Subject": subj, "Teacher": teacher, "Slot": "-", "Status": "Unplaced"})
    return timetable


# SHOW GRIDS + PRINT / DOWNLOAD

if st.button("✨ Generate Timetables", type="primary"):
    timetable = generate()

    def short_teacher(n):
        return n.split()[-1] if n else ""
    def short_subject(subj):
        return {"English": "ENG", "Combined Science": "C/SCIE", "Economics": "ECOS", "Mathematics": "MATHS"}.get(subj, subj.upper())

    display_days = ["Mon", "Tue", "Wed", "Thur", "Frid", "Sat"]
    day_map = {"Mon": "Mon", "Tue": "Tue", "Wed": "Wed", "Thu": "Thur", "Fri": "Frid", "Sat": "Sat"}

    for s in st.session_state.students:
        name = s["Name"]
        st.markdown(f"### {name.upper()} — {s['Level']}")
        grid = {d: {t: "" for t in times} for d in display_days}
        for row in timetable:
            if row["Student"] != name or row["Status"] != "Placed":
                continue
            day, time = row["Slot"].split(" ", 1)
            grid[day_map.get(day, day)][time] = f"{short_subject(row['Subject'])} {short_teacher(row['Teacher'])}"
        st.table(pd.DataFrame.from_dict(grid, orient="index", columns=times))

    result = pd.DataFrame(timetable)
    unplaced = result[result["Status"] == "Unplaced"]
    if len(unplaced) > 0:
        st.warning("Unplaced sessions:")
        st.dataframe(unplaced)
    else:
        st.success("All sessions placed!")

    # Print / Download
    st.divider()
    st.subheader("🖨️ Print / Download")
    st.write("To print: Press **Ctrl + P** (or Cmd + P on Mac) in your browser → Print → Save as PDF")

    all_grids = []
    for s in st.session_state.students:
        name = s["Name"]
        grid = {d: {t: "" for t in times} for d in display_days}
        for row in timetable:
            if row["Student"] != name or row["Status"] != "Placed":
                continue
            day, time = row["Slot"].split(" ", 1)
            grid[day_map.get(day, day)][time] = f"{short_subject(row['Subject'])} {short_teacher(row['Teacher'])}"
        for day in display_days:
            all_grids.append({"Student": name, "Level": s["Level"], "Day": day, **grid[day]})

    download_df = pd.DataFrame(all_grids)
    csv = download_df.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Download as CSV (opens in Excel)", csv, "timetables.csv", "text/csv")

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for s in st.session_state.students:
            sub = download_df[download_df["Student"] == s["Name"]].drop(columns=["Student"])
            sub.to_excel(writer, sheet_name=s["Name"][:31], index=False)
        download_df.to_excel(writer, sheet_name="All", index=False)
    st.download_button("⬇️ Download as Excel", output.getvalue(), "timetables.xlsx")
