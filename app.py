import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import os

# Set page configuration
st.set_page_config(page_title="Student Information System", layout="wide", page_icon="🎓")

# ----------------------------------------------------------------------------
# Data Loading & Generation
# ----------------------------------------------------------------------------
@st.cache_data
def load_data():
    file_path = "student_information_system_100_students.xlsx"
    
    # Try to load from Excel if provided
    if os.path.exists(file_path):
        try:
            xls = pd.ExcelFile(file_path)
            students = pd.read_excel(xls, 'Students')
            departments = pd.read_excel(xls, 'Departments')
            courses = pd.read_excel(xls, 'Courses')
            marks = pd.read_excel(xls, 'Marks')
            reports = pd.read_excel(xls, 'Reports')
            return students, departments, courses, marks, reports
        except Exception as e:
            st.warning(f"Could not read from {file_path}. Generating fallback data... Error: {e}")
            
    # Fallback: Generate the sample dataset directly inside the code
    np.random.seed(42)
    
    # 2. Departments
    departments = pd.DataFrame({
        "DepartmentID": [1, 2, 3, 4],
        "DepartmentName": ["Computer Science", "Electrical Engineering", "Mechanical Engineering", "Business Admin"]
    })
    
    # 1. Students
    n_students = 100
    genders = ["Male", "Female"]
    curr_year_options = [1, 2, 3, 4]
    students = pd.DataFrame({
        "StudentID": range(1001, 1001 + n_students),
        "StudentName": [f"Student {i}" for i in range(1, n_students + 1)],
        "Age": np.random.randint(18, 25, n_students),
        "Gender": np.random.choice(genders, n_students),
        "DepartmentID": np.random.choice(departments["DepartmentID"], n_students),
        "Year": np.random.choice(curr_year_options, n_students)
    })
    
    # 3. Courses
    courses = pd.DataFrame({
        "CourseID": [101, 102, 201, 202, 301, 302, 401, 402],
        "CourseName": [
            "Intro to CS", "Data Structures", 
            "Circuits", "Signals", 
            "Thermodynamics", "Fluid Mechanics", 
            "Accounting", "Marketing"
        ],
        "DepartmentID": [1, 1, 2, 2, 3, 3, 4, 4],
        "Credits": [3, 4, 3, 3, 4, 3, 3, 3]
    })
    
    # 4. Marks
    marks_list = []
    for _, student in students.iterrows():
        dept_courses = courses[courses["DepartmentID"] == student["DepartmentID"]]["CourseID"].tolist()
        if not dept_courses:
            continue
        num_courses = np.random.randint(1, len(dept_courses) + 1)
        taken_courses = np.random.choice(dept_courses, num_courses, replace=False)
        for course in taken_courses:
            mark = np.random.randint(40, 100)
            if mark >= 90: grade = 'A'
            elif mark >= 80: grade = 'B'
            elif mark >= 70: grade = 'C'
            elif mark >= 60: grade = 'D'
            else: grade = 'F'
            marks_list.append({"StudentID": student["StudentID"], "CourseID": course, "Marks": mark, "Grade": grade})
    marks = pd.DataFrame(marks_list)
    
    # 5. Reports
    reports_list = []
    for sid, group in marks.groupby("StudentID"):
        avg_marks = round(group["Marks"].mean(), 2)
        result = "Pass" if avg_marks >= 60 else "Fail" # passing criteria assumption
        reports_list.append({"StudentID": sid, "AverageMarks": avg_marks, "Result": result})
    reports = pd.DataFrame(reports_list)
    
    return students, departments, courses, marks, reports

students, departments, courses, marks, reports = load_data()

# Create a master dataframe for easier filtering across charts
# Inner joins to ensure complete records
master_df = marks.merge(students, on="StudentID", how="inner")
master_df = master_df.merge(departments, on="DepartmentID", how="inner")
# Drop the DepartmentID from courses before merge to avoid _x _y columns, we join on CourseID
master_df = master_df.merge(courses[['CourseID', 'CourseName', 'Credits']], on="CourseID", how="inner")
master_df = master_df.merge(reports, on="StudentID", how="inner")

# ----------------------------------------------------------------------------
# Sidebar Filters
# ----------------------------------------------------------------------------
st.sidebar.header("Dashboard Filters")

# Filter logic
all_departments = sorted(master_df["DepartmentName"].unique().tolist())
all_genders = sorted(master_df["Gender"].unique().tolist())
all_years = sorted(master_df["Year"].unique().tolist())
all_grades = sorted(master_df["Grade"].unique().tolist())

selected_departments = st.sidebar.multiselect("Department", all_departments, default=all_departments)
selected_genders = st.sidebar.multiselect("Gender", all_genders, default=all_genders)
selected_years = st.sidebar.multiselect("Academic Year", all_years, default=all_years)
selected_grades = st.sidebar.multiselect("Grade", all_grades, default=all_grades)

# Apply filters
filtered_df = master_df[
    (master_df["DepartmentName"].isin(selected_departments)) &
    (master_df["Gender"].isin(selected_genders)) &
    (master_df["Year"].isin(selected_years)) &
    (master_df["Grade"].isin(selected_grades))
]

# ----------------------------------------------------------------------------
# Main Dashboard UI
# ----------------------------------------------------------------------------
st.title("Student Information System Dashboard")

# KPI Cards
if not filtered_df.empty:
    total_students = filtered_df["StudentID"].nunique()
    total_departments = filtered_df["DepartmentID"].nunique()
    total_courses = filtered_df["CourseID"].nunique()
    avg_marks_overall = filtered_df["Marks"].mean()
else:
    total_students = 0
    total_departments = 0
    total_courses = 0
    avg_marks_overall = 0.0

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Total Students", f"{total_students}")
with col2:
    st.metric("Total Departments", f"{total_departments}")
with col3:
    st.metric("Total Courses", f"{total_courses}")
with col4:
    st.metric("Average Marks", f"{avg_marks_overall:.2f}" if avg_marks_overall else "0")

st.markdown("---")

if not filtered_df.empty:
    # Row 1 of Charts
    fig_col1, fig_col2 = st.columns(2)
    
    with fig_col1:
        # 1. Bar chart for Students by Department
        students_per_dept = filtered_df.groupby("DepartmentName")["StudentID"].nunique().reset_index()
        students_per_dept.rename(columns={"StudentID": "Student Count"}, inplace=True)
        fig1 = px.bar(students_per_dept, x="DepartmentName", y="Student Count", 
                      title="Students by Department",
                      color="DepartmentName",
                      color_discrete_sequence=px.colors.qualitative.Pastel)
        st.plotly_chart(fig1, use_container_width=True)

    with fig_col2:
        # 2. Bar chart for Average Marks by Department
        avg_marks_dept = filtered_df.groupby("DepartmentName")["Marks"].mean().reset_index()
        fig2 = px.bar(avg_marks_dept, x="DepartmentName", y="Marks", 
                      title="Average Marks by Department",
                      color="DepartmentName",
                      color_discrete_sequence=px.colors.qualitative.Set2)
        st.plotly_chart(fig2, use_container_width=True)

    # Row 2 of Charts
    fig_col3, fig_col4, fig_col5 = st.columns(3)
    
    with fig_col3:
        # 3. Pie chart for Pass vs Fail ratio
        # Calculate pass/fail per student to avoid double counting from courses
        student_results = filtered_df.drop_duplicates(subset=["StudentID"])
        result_counts = student_results["Result"].value_counts().reset_index()
        result_counts.columns = ["Result", "Count"] # explicitly rename columns
        fig3 = px.pie(result_counts, names="Result", values="Count", 
                      title="Pass vs Fail Ratio", hole=0.4,
                      color="Result", 
                      color_discrete_map={"Pass": "lightgreen", "Fail": "salmon"})
        st.plotly_chart(fig3, use_container_width=True)

    with fig_col4:
        # 4. Bar chart for Grade Distribution
        grade_counts = filtered_df["Grade"].value_counts().reset_index()
        grade_counts.columns = ["Grade", "Count"]
        # order grades A -> F
        grade_order = ['A', 'B', 'C', 'D', 'F']
        grade_counts['Grade'] = pd.Categorical(grade_counts['Grade'], categories=grade_order, ordered=True)
        grade_counts = grade_counts.sort_values('Grade')
        
        fig4 = px.bar(grade_counts, x="Grade", y="Count", 
                      title="Grade Distribution",
                      color="Grade",
                      color_discrete_sequence=px.colors.qualitative.Prism)
        st.plotly_chart(fig4, use_container_width=True)

    with fig_col5:
        # 5. Line chart for Average Marks by Year
        avg_marks_year = filtered_df.groupby("Year")["Marks"].mean().reset_index()
        # Sort by Year to make line chart sequential
        avg_marks_year = avg_marks_year.sort_values(by="Year")
        fig5 = px.line(avg_marks_year, x="Year", y="Marks", markers=True,
                       title="Average Marks by Academic Year",
                       line_shape="spline")
        st.plotly_chart(fig5, use_container_width=True)

else:
    st.info("No data available for the selected filters.")

# ----------------------------------------------------------------------------
# Data Table Section
# ----------------------------------------------------------------------------
st.markdown("---")
st.subheader("Raw Data View")

with st.expander("Expand to view detailed student and course data"):
    # Selecting columns that are highly relevant to show and look clean
    display_columns = [
        "StudentID", "StudentName", "Age", "Gender", "Year", 
        "DepartmentName", "CourseName", "Credits", "Marks", "Grade", "AverageMarks", "Result"
    ]
    if not filtered_df.empty:
        st.dataframe(filtered_df[display_columns].sort_values(by=["StudentID", "CourseName"]), use_container_width=True)
    else:
        st.warning("No data to display.")

# ----------------------------------------------------------------------------
# Footer
# ----------------------------------------------------------------------------
st.markdown("<br><br>", unsafe_allow_html=True)
st.markdown(
    """
    <div style='text-align: center; color: gray; font-style: italic;'>
        Minor Project Submission – Academic Dashboard
    </div>
    """, 
    unsafe_allow_html=True
)
