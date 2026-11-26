import csv
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
STUDENTS = BASE / "students.csv"
ATTENDANCE = BASE / "attendance.csv"
REPORTS = BASE / "reports"
STUDENT_FIELDS = ["roll_no", "name", "class_name"]
ATTENDANCE_FIELDS = ["date", "roll_no", "status"]
REPORT_FIELDS = ["roll_no", "name", "class_name", "total_days", "present",
                 "absent", "percentage", "status"]
STATUS = {"present": "Present", "p": "Present", "absent": "Absent", "a": "Absent"}
MENU = """
STUDENT ATTENDANCE AND REPORTING SYSTEM

1. List students
2. Add a student
3. Mark attendance for a date
4. Show attendance records
5. Attendance of one student
6. Student-wise report
7. Class-wise report
8. Students below attendance threshold
9. Validate an attendance CSV file
0. Exit
m. Show this menu
"""


def clean(value):
    return (value or "").strip()


def read_csv(path):
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def write_csv(path, fields, rows):
    path.parent.mkdir(exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def parse_date(text):
    try:
        return datetime.strptime(text.strip(), "%Y-%m-%d").date().isoformat()
    except (ValueError, AttributeError):
        return None


def load_students():
    students = {}
    for row in read_csv(STUDENTS):
        roll, name, cls = (clean(row.get(k)) for k in STUDENT_FIELDS)
        if roll and name and cls:
            students[roll.upper()] = {"name": name, "class": cls.upper()}
    return students


def check_row(row, students):
    raw = [clean(row.get(k)) for k in ATTENDANCE_FIELDS]
    if not all(raw):
        return None, "Missing value"
    date, roll, status = parse_date(raw[0]), raw[1].upper(), STATUS.get(raw[2].lower())
    if date is None:
        return None, f"Invalid date '{raw[0]}' (use YYYY-MM-DD)"
    if roll not in students:
        return None, f"Unknown roll number '{roll}'"
    if status is None:
        return None, f"Invalid status '{raw[2]}'"
    return {"date": date, "roll_no": roll, "status": status}, None


def load_attendance(students, path=ATTENDANCE):
    records, errors, seen = [], [], set()
    for number, row in enumerate(read_csv(path), start=2):
        record, error = check_row(row, students)
        if record:
            key = (record["date"], record["roll_no"])
            if key in seen:
                record, error = None, f"Duplicate entry for {key[1]} on {key[0]}"
            seen.add(key)
        if record:
            records.append(record)
        else:
            errors.append((number, error))
    return records, errors


def get_data():
    students = load_students()
    if not students:
        print("[ERROR] No students found. Add students first.")
        return None
    records, errors = load_attendance(students)
    if errors:
        print(f"[WARNING] {len(errors)} invalid row(s) skipped. Use option 9.")
    return students, records


def ask_threshold():
    while True:
        text = input("Threshold % (Enter for 75): ").strip()
        if not text:
            return 75.0
        try:
            value = float(text)
        except ValueError:
            print("[ERROR] Enter a number.")
            continue
        if 0 <= value <= 100:
            return value
        print("[ERROR] Threshold must be between 0 and 100.")


def student_stats(students, records, threshold):
    statuses = {roll: [r["status"] for r in records if r["roll_no"] == roll]
                for roll in students}
    stats = []
    for roll, info in sorted(students.items()):
        days, attended = len(statuses[roll]), statuses[roll].count("Present")
        pct = round(attended * 100 / days, 2) if days else 0.0
        status = "No Data" if not days else "LOW" if pct < threshold else "OK"
        stats.append({"roll_no": roll, "name": info["name"],
                      "class_name": info["class"], "total_days": days,
                      "present": attended, "absent": days - attended,
                      "percentage": pct, "status": status})
    return stats


def class_stats(stats):
    rows = []
    for cls in sorted({s["class_name"] for s in stats}):
        members = [s for s in stats if s["class_name"] == cls]
        rated = [s["percentage"] for s in members if s["status"] != "No Data"]
        rows.append({"class_name": cls, "students": len(members),
                     "average": round(sum(rated) / len(rated), 2) if rated else 0.0,
                     "highest": max(rated, default=0.0),
                     "lowest": min(rated, default=0.0),
                     "below": sum(1 for s in members if s["status"] == "LOW")})
    return rows


def get_stats():
    data = get_data()
    if not data:
        return None, None
    threshold = ask_threshold()
    return student_stats(*data, threshold), threshold


def print_table(headers, rows):
    if not rows:
        print("(none)")
        return
    rows = [[str(cell) for cell in row] for row in rows]
    widths = [max(len(h), *(len(r[i]) for r in rows)) for i, h in enumerate(headers)]
    border = "+" + "+".join("-" * (w + 2) for w in widths) + "+"

    def show(cells):
        print("| " + " | ".join(c.ljust(w) for c, w in zip(cells, widths)) + " |")

    print(border)
    show(headers)
    print(border)
    for row in rows:
        show(row)
    print(border)


def save_report(filename, fields, rows):
    write_csv(REPORTS / filename, fields, rows)
    print(f"Saved reports/{filename}")


def show_students():
    students = load_students()
    rows = [[roll, s["name"], s["class"]] for roll, s in sorted(students.items())]
    print_table(["Roll No", "Name", "Class"], rows)
    print(f"Total students: {len(rows)}")


def add_student():
    roll = input("Roll number: ").strip().upper()
    name = " ".join(input("Name: ").split())
    cls = input("Class (e.g. CSU06): ").strip().upper()
    if not (roll and name and cls):
        print("[ERROR] Roll number, name and class are all required.")
        return
    if roll in load_students():
        print(f"[ERROR] Roll number {roll} already exists.")
        return
    new = {"roll_no": roll, "name": name, "class_name": cls}
    write_csv(STUDENTS, STUDENT_FIELDS, read_csv(STUDENTS) + [new])
    print(f"Added {name} ({roll}) to class {cls}.")


def mark_attendance():
    text = input("Date YYYY-MM-DD (Enter for today): ").strip()
    date = parse_date(text or datetime.today().strftime("%Y-%m-%d"))
    if date is None:
        print(f"[ERROR] Invalid date '{text}'. Use YYYY-MM-DD.")
        return
    data = get_data()
    if not data:
        return
    students, records = data
    done = {r["roll_no"] for r in records if r["date"] == date}
    pending = [roll for roll in sorted(students) if roll not in done]
    if not pending:
        print(f"[INFO] Attendance for {date} is already recorded.")
        return
    answer = input("Absent roll numbers (space separated): ")
    absent = {a.upper() for a in answer.split()}
    unknown = sorted(absent - set(students))
    if unknown:
        print(f"[ERROR] Unknown roll number(s): {', '.join(unknown)}")
        return
    new = [{"date": date, "roll_no": roll,
            "status": "Absent" if roll in absent else "Present"} for roll in pending]
    write_csv(ATTENDANCE, ATTENDANCE_FIELDS, read_csv(ATTENDANCE) + new)
    present = sum(1 for r in new if r["status"] == "Present")
    print(f"Saved {len(new)} records for {date}: {present} present, "
          f"{len(new) - present} absent.")


def show_records():
    data = get_data()
    if not data:
        return
    students, records = data
    roll = input("Roll number (Enter for all): ").strip().upper()
    date = input("Date YYYY-MM-DD (Enter for all): ").strip()
    last = input("Show last how many (Enter for all): ").strip()
    if last and not (last.isdigit() and int(last) > 0):
        print("[ERROR] Enter a whole number greater than 0.")
        return
    rows = [[r["date"], r["roll_no"], students[r["roll_no"]]["name"], r["status"]]
            for r in records
            if (not date or r["date"] == date) and (not roll or r["roll_no"] == roll)]
    rows = rows[-int(last):] if last else rows
    print_table(["Date", "Roll No", "Name", "Status"], rows)
    print(f"Records shown: {len(rows)}")


def show_student():
    data = get_data()
    if not data:
        return
    students, records = data
    roll = input("Roll number: ").strip().upper()
    if roll not in students:
        print(f"[ERROR] Roll number '{roll}' not found.")
        return
    threshold = ask_threshold()
    s = next(x for x in student_stats(students, records, threshold)
             if x["roll_no"] == roll)
    dates = [r["date"] for r in records
             if r["roll_no"] == roll and r["status"] == "Absent"]
    print(f"Name          : {s['name']}")
    print(f"Roll number   : {roll}")
    print(f"Class         : {s['class_name']}")
    print(f"Days present  : {s['present']} of {s['total_days']}")
    print(f"Attendance    : {s['percentage']:.2f}%")
    print(f"Status        : {s['status']} (threshold {threshold:g}%)")
    print(f"Absent on     : {', '.join(dates) if dates else '-'}")


def student_report():
    stats, _ = get_stats()
    if stats is None:
        return
    print_table(["Roll No", "Name", "Class", "Days", "Present", "Absent",
                 "Att %", "Status"],
                [[s["roll_no"], s["name"], s["class_name"], s["total_days"],
                  s["present"], s["absent"], f"{s['percentage']:.2f}%", s["status"]]
                 for s in stats])
    save_report("student_report.csv", REPORT_FIELDS, stats)


def class_report():
    stats, threshold = get_stats()
    if stats is None:
        return
    rows = class_stats(stats)
    print_table(["Class", "Students", "Average %", "Highest %", "Lowest %",
                 f"Below {threshold:g}%"],
                [[c["class_name"], c["students"], f"{c['average']:.2f}",
                  f"{c['highest']:.2f}", f"{c['lowest']:.2f}", c["below"]]
                 for c in rows])
    save_report("class_report.csv",
                ["class_name", "students", "average", "highest", "lowest", "below"],
                rows)


def low_attendance():
    stats, threshold = get_stats()
    if stats is None:
        return
    low = sorted((s for s in stats if s["status"] == "LOW"),
                 key=lambda s: s["percentage"])
    print_table(["Roll No", "Name", "Class", "Present", "Days", "Att %"],
                [[s["roll_no"], s["name"], s["class_name"], s["present"],
                  s["total_days"], f"{s['percentage']:.2f}%"] for s in low])
    print(f"Students below {threshold:g}%: {len(low)} of {len(stats)}")
    save_report("low_attendance.csv", REPORT_FIELDS, low)


def validate_file():
    name = input("CSV file to check (Enter for attendance.csv): ").strip()
    path = BASE / (name or "attendance.csv")
    if not path.exists():
        print(f"[ERROR] File not found: {path.name}")
        return
    students = load_students()
    if not students:
        print("[ERROR] No students found. Add students first.")
        return
    records, errors = load_attendance(students, path)
    print(f"Rows checked: {len(records) + len(errors)} | "
          f"valid: {len(records)} | invalid: {len(errors)}")
    if errors:
        print_table(["Row", "Problem"], errors)


def main():
    actions = {"1": show_students, "2": add_student, "3": mark_attendance,
               "4": show_records, "5": show_student, "6": student_report,
               "7": class_report, "8": low_attendance, "9": validate_file}
    print(MENU)
    while True:
        choice = input("Enter choice: ").strip().lower()
        if choice == "0":
            print("Goodbye!")
            break
        if choice == "m":
            print(MENU)
        elif choice in actions:
            try:
                actions[choice]()
            except (OSError, UnicodeDecodeError, csv.Error) as error:
                print(f"[ERROR] File problem: {error}")
                print("Close the CSV file if it is open in Excel and try again.")
            print()
        else:
            print("[ERROR] Enter a number from 0 to 9, or m for the menu.\n")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nProgram stopped.")
