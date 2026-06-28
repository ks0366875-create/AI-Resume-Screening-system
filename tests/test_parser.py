from utils.parser import parse_resume_structure


SAMPLE_RESUME = """
Sohan Kumar
+91 9876543210
sohan@example.com
https://linkedin.com/in/sohan
https://github.com/sohan
https://www.sohan.dev

Job ID: 12345
Date of Birth: 15/06/2000
Address: Bangalore, India

Summary
Experienced software engineer with strong problem solving skills.

Education
Bachelor of Engineering in Computer Science
Cambridge Institute of Technology, Bangalore
CGPA: 8.7
2019 - 2023

Experience
Software Engineer at Tech Corp
2022 - Present
Developed backend services using Java and Spring Boot.

Projects
Resume Screening System
Built an AI resume screening application with Flask and Python.

Technical Skills
Python, Java, SQL, Flask, Django, PostgreSQL, Git
Soft Skills
Communication, Leadership, Teamwork
Certifications
AWS Certified Developer
Languages
English, Hindi
Achievements
Won hackathon 2023
Internships
Software Intern at ABC Solutions
Hobbies
Reading, Cricket
"""


def test_parse_resume_structure_extracts_expected_fields():
    data = parse_resume_structure(SAMPLE_RESUME)

    assert data["name"] == "Sohan Kumar"
    assert data["phone"] == "+91 9876543210"
    assert data["email"] == "sohan@example.com"
    assert data["linkedin"] == "https://linkedin.com/in/sohan"
    assert data["github"] == "https://github.com/sohan"
    assert data["portfolio"] == "https://www.sohan.dev"
    assert data["job_id"] == "12345"
    assert data["date_of_birth"] == "15/06/2000"
    assert data["address"] == "Bangalore, India"
    assert data["summary"].startswith("Experienced software engineer")

    assert len(data["education"]) == 1
    assert data["education"][0]["degree"] == "Bachelor of Engineering"
    assert data["education"][0]["branch"] == "Computer Science"
    assert data["education"][0]["college"] == "Cambridge Institute of Technology"
    assert data["education"][0]["location"] == "Bangalore"
    assert data["education"][0]["cgpa"] == "8.7"
    assert data["education"][0]["start_date"] == "2019"
    assert data["education"][0]["end_date"] == "2023"

    assert len(data["experience"]) == 1
    assert data["experience"][0]["company"] == "Tech Corp"
    assert data["experience"][0]["designation"] == "Software Engineer"
    assert data["experience"][0]["start_date"] == "2022"
    assert data["experience"][0]["end_date"] == "Present"

    assert len(data["projects"]) == 1
    assert data["projects"][0]["title"] == "Resume Screening System"
    assert data["projects"][0]["technologies"] == ["Flask", "Python"]

    assert "Python" in data["technical_skills"]
    assert "Java" in data["technical_skills"]
    assert "Communication" in data["soft_skills"]
    assert "AWS Certified Developer" in data["certifications"]
    assert "English" in data["languages"]
    assert "Reading" in data["hobbies"]
    assert data["github"] is not None
