import csv
import random
from datetime import date, timedelta
from pathlib import Path

BASE = Path(__file__).resolve().parent
random.seed(42)

CSU06 = ["Aarav Sharma", "Ananya Singh", "Rohan Gupta", "Diya Patel", "Kabir Mehta",
         "Isha Verma", "Vihaan Reddy", "Shorya Kumar", "Saanvi Nair", "Arjun Malhotra",
         "Meera Iyer", "Aditya Joshi", "Kavya Bansal", "Reyansh Kapoor", "Tanvi Desai",
         "Yash Chauhan", "Sulav Bhandari", "Riya Saxena", "Dev Agarwal", "Pooja Yadav",
         "Harsh Vardhan", "Nisha Kumari", "Karan Thakur", "Simran Kaur",
         "Vinay Kumar Choudhary"]
CSU07 = ["Manav Bhatia", "Jiya Choudhary", "Nikhil Rana", "Neha Tiwari", "Ishaan Kohli",
         "Priya Rawat", "Ayush Pandey", "Sneha Jain", "Lakshay Dubey", "Anjali Sinha"]
RATES = [0.95, 0.90, 0.88, 0.72, 0.94, 0.85, 0.66, 0.92, 0.97, 0.89, 0.80, 0.91, 0.62,
         0.87, 0.93, 0.78, 0.88, 0.95, 0.70, 0.84, 0.96, 0.74, 0.90, 0.82, 0.94,
         0.90, 0.86, 0.68, 0.93, 0.97, 0.79, 0.88, 0.64, 0.91, 0.85]
HOLIDAYS = {date(2026, 10, 2)}
INVALID = [
    ("2026-09-01", "2K26CSU06N008", "Present"),
    ("2026-09-01", "2K26CSU06N017", "Absent"),
    ("2026-09-01", "2K26CSU06N017", "Present"),
    ("2026-09-32", "2K26CSU06N025", "Present"),
    ("01/09/2026", "2K26CSU06N001", "Present"),
    ("2026-09-01", "2K26CSU06N999", "Present"),
    ("2026-09-01", "2K26CSU06N002", "Maybe"),
    ("2026-09-01", "2K26CSU06N003", ""),
    ("", "2K26CSU06N004", "Present"),
    ("2026-09-02", "2k26csu06n005", "p"),
]


def write(filename, header, rows):
    with open(BASE / filename, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)
    print(f"Created {filename} ({len(rows)} rows)")


def main():
    students = [(f"2K26CSU06N{i:03d}", n, "CSU06") for i, n in enumerate(CSU06, 1)]
    students += [(f"2K26CSU07N{i:03d}", n, "CSU07") for i, n in enumerate(CSU07, 1)]
    days, day = [], date(2026, 9, 1)
    while len(days) < 30:
        if day.weekday() < 5 and day not in HOLIDAYS:
            days.append(day)
        day += timedelta(days=1)
    attendance = [(d.isoformat(), roll,
                   "Present" if random.random() < rate else "Absent")
                  for d in days for (roll, _, _), rate in zip(students, RATES)]
    write("students.csv", ["roll_no", "name", "class_name"], students)
    write("attendance.csv", ["date", "roll_no", "status"], attendance)
    write("sample_invalid_attendance.csv", ["date", "roll_no", "status"], INVALID)


if __name__ == "__main__":
    main()
