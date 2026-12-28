/* ==========================================================================
   SCHONO – Shared Core Data Store, Navigation, Help System & Utilities
   Frontend Demonstration Only: uses sample data & browser localStorage.
   ========================================================================== */

(function () {
  "use strict";

  const STORAGE_KEYS = {
    profile: "schono_profile_v1",
    docs: "schono_docs_v1",
    saved: "schono_saved_v1",
    notifications: "schono_notifications_v1",
    applications: "schono_applications_v1",
    authUser: "schono_auth_user_v1"
  };

  /* ---- Realistic Sample Scholarship Dataset (Demonstration Data) ---- */
  const SCHOLARSHIPS = [
    {
      id: 1,
      name: "Pudhumai Penn Higher Education Assurance Scheme",
      provider: "Government of Tamil Nadu (Social Welfare Dept.)",
      providerType: "Government",
      category: "Merit & Women Empowerment",
      state: "Tamil Nadu",
      educationLevels: ["Undergraduate", "Diploma", "ITI"],
      maxIncome: 800000,
      minPercentage: 50,
      communities: ["All"],
      gender: "Female",
      amount: "₹12,000 / year",
      amountNumeric: 12000,
      deadline: "2027-01-20",
      icon: "bi-mortarboard-fill",
      eligibilitySummary: "Female students from TN govt. schools (Classes 6–12) pursuing UG, Diploma, or ITI.",
      description:
        "A flagship Tamil Nadu initiative encouraging girl students who studied in government schools from Classes 6 to 12 to pursue higher education by offering monthly financial assistance of ₹1,000 directly to their bank account until course completion.",
      benefits: [
        "₹1,000 per month (₹12,000 annually) direct benefit transfer.",
        "Covers undergraduate degree, diploma, and ITI courses across Tamil Nadu.",
        "Renewable each academic year subject to continued enrolment and attendance.",
        "Supports tuition support, books, hostel essentials, and commuting costs."
      ],
      academicReq: "Completed Classes 6 to 12 in a Tamil Nadu government school and currently enrolled in a recognized UG, Diploma, or ITI program.",
      incomeReq: "No rigid upper ceiling for eligible govt.-school girl students (demo rule checks ≤ ₹8,00,000 for priority flag).",
      requiredDocs: [
        "Aadhaar Card & Bank Passbook (seeded)",
        "Government School Study Certificate (Classes 6–12)",
        "College Bonafide Certificate",
        "12th Standard Mark Sheet"
      ],
      procedureSteps: [
        "Verify school study records through the college nodal officer.",
        "Submit the digital application on the state portal (demo flow in SCHONO).",
        "Upload academic certificate and bank details for verification.",
        "Track nodal officer approval and disbursement status."
      ],
      matchScore: 96,
      matchReason: "Recommended based on your academic performance, course, Tamil Nadu residency, and family income profile (simulated rule score).",
      matchFactors: ["Tamil Nadu", "UG Course", "Academic Score", "Income Fit"]
    },
    {
      id: 2,
      name: "Tamil Nadu First Graduate Tuition Fee Concession",
      provider: "Directorate of Technical Education (DoTE), Tamil Nadu",
      providerType: "Government",
      category: "First Graduate",
      state: "Tamil Nadu",
      educationLevels: ["Undergraduate"],
      maxIncome: 500000,
      minPercentage: 60,
      communities: ["All"],
      gender: "All",
      amount: "₹25,000 / year",
      amountNumeric: 25000,
      deadline: "2027-02-05",
      icon: "bi-award-fill",
      eligibilitySummary: "First graduate in the family admitted to professional UG courses in Tamil Nadu.",
      description:
        "Provides annual tuition fee concession to students who are the very first member of their family to pursue a university degree in Engineering, Medicine, Agriculture, Law, or allied professional disciplines in Tamil Nadu.",
      benefits: [
        "Up to ₹25,000 annual tuition fee concession for engineering/professional courses.",
        "Reduces financial burden across all 4 years of the undergraduate degree.",
        "Can be combined with select non-tuition welfare stipends where permitted."
      ],
      academicReq: "Minimum 60% aggregate in Class 12 and admission through authorized Tamil Nadu counselling (e.g., TNEA).",
      incomeReq: "Demo eligibility benchmark: annual family income ≤ ₹5,00,000.",
      requiredDocs: [
        "First Graduate Certificate from Tahsildar",
        "Income Certificate",
        "Class 10 & 12 Mark Sheets",
        "Counselling Allotment Order"
      ],
      procedureSteps: [
        "Obtain the First Graduate Certificate via e-Sevai / Tahsildar office.",
        "Submit concession details during college admission / renewal window.",
        "Upload supporting certificates for institution verification.",
        "Receive tuition fee adjustment directly in semester billing."
      ],
      matchScore: 93,
      matchReason: "Recommended based on your undergraduate engineering course, Tamil Nadu location, and family income bracket (simulated).",
      matchFactors: ["Engineering UG", "Income ≤ ₹5L", "TN Domicile"]
    },
    {
      id: 3,
      name: "BC / MBC / DNC Post-Matric Scholarship",
      provider: "Government of Tamil Nadu (BC, MBC & MW Dept.)",
      providerType: "Government",
      category: "Community & Welfare",
      state: "Tamil Nadu",
      educationLevels: ["Undergraduate", "Postgraduate", "Diploma", "Higher Secondary"],
      maxIncome: 250000,
      minPercentage: 55,
      communities: ["BC", "MBC", "DNC"],
      gender: "All",
      amount: "₹18,500 / year",
      amountNumeric: 18500,
      deadline: "2027-01-12",
      icon: "bi-bank2",
      eligibilitySummary: "BC/MBC/DNC students in Tamil Nadu with family income ≤ ₹2,50,000.",
      description:
        "Supports students belonging to Backward Classes, Most Backward Classes, and Denotified Communities pursuing post-matriculation studies at recognized government, aided, or self-financing institutions in Tamil Nadu.",
      benefits: [
        "Reimbursement of tuition, examination, and special academic fees.",
        "Annual maintenance allowance for day scholars and hostellers.",
        "Direct benefit transfer into the student's Aadhaar-linked bank account."
      ],
      academicReq: "Minimum 55% in the previous qualifying examination with regular attendance.",
      incomeReq: "Annual family income must not exceed ₹2,50,000.",
      requiredDocs: [
        "Community Certificate (BC/MBC/DNC)",
        "Valid Income Certificate",
        "Previous Year Mark Sheet",
        "Institution Fee Receipt & Bonafide"
      ],
      procedureSteps: [
        "Confirm student details through the institution scholarship clerk.",
        "Upload valid community and income certificates.",
        "Institution forwards the verified list to the District BC/MBC Welfare Officer.",
        "Track approval and sanction order online."
      ],
      matchScore: 91,
      matchReason: "Recommended based on your community category, family income below ₹2.5L, and academic standing (simulated).",
      matchFactors: ["BC/MBC/DNC", "Income ≤ ₹2.5L", "TN Institution"]
    },
    {
      id: 4,
      name: "Central Sector Scheme of Scholarships (CSSS)",
      provider: "Ministry of Education, Government of India",
      providerType: "Government",
      category: "Merit-cum-Means",
      state: "All India",
      educationLevels: ["Undergraduate", "Postgraduate"],
      maxIncome: 450000,
      minPercentage: 80,
      communities: ["All"],
      gender: "All",
      amount: "₹20,000 / year",
      amountNumeric: 20000,
      deadline: "2027-02-28",
      icon: "bi-flag-fill",
      eligibilitySummary: "Top 20th percentile Class 12 students with annual family income ≤ ₹4,50,000.",
      description:
        "A prestigious central government merit-cum-means scholarship administered via the National Scholarship Portal (NSP) to support meritorious students from low-income families across regular UG and PG courses.",
      benefits: [
        "₹12,000/year during first three years of UG; ₹20,000/year in 4th/5th year and PG.",
        "Pan-India recognition across UGC/AICTE recognized institutions.",
        "Simple annual renewal requiring 50%+ marks and 75% attendance."
      ],
      academicReq: "Minimum 80% in Class 12 board examination (top 20th percentile of relevant stream).",
      incomeReq: "Annual parental/family income ≤ ₹4,50,000.",
      requiredDocs: [
        "Class 12 Board Mark Sheet",
        "Family Income Certificate",
        "Aadhaar Card",
        "Bonafide Student Certificate"
      ],
      procedureSteps: [
        "Register on the National Scholarship Portal (NSP) with One-Time Registration.",
        "Fill personal, academic, and bank details accurately.",
        "Upload income and academic certificates and lock the application.",
        "Complete institute and state nodal officer verification."
      ],
      matchScore: 89,
      matchReason: "Recommended because your academic percentage exceeds 80% and your family income meets the central threshold (simulated).",
      matchFactors: ["80%+ Merit", "Income ≤ ₹4.5L", "All India"]
    },
    {
      id: 5,
      name: "AICTE Pragati Scholarship for Girl Students",
      provider: "All India Council for Technical Education (AICTE)",
      providerType: "Government",
      category: "STEM & Women",
      state: "All India",
      educationLevels: ["Undergraduate", "Diploma"],
      maxIncome: 800000,
      minPercentage: 65,
      communities: ["All"],
      gender: "Female",
      amount: "₹50,000 / year",
      amountNumeric: 50000,
      deadline: "2027-01-31",
      icon: "bi-cpu-fill",
      eligibilitySummary: "Female students in AICTE-approved degree/diploma programs; family income ≤ ₹8,00,000.",
      description:
        "Empowering young women to pursue technical education in Engineering, Technology, and Diploma disciplines by offering substantial annual financial assistance for tuition, equipment, and academic software.",
      benefits: [
        "₹50,000 lump-sum assistance every year of study (up to 4 years).",
        "Covers tuition fee, laptop/computer purchase, books, and exam fees.",
        "Available for up to two girl children per family."
      ],
      academicReq: "Admitted to 1st year (or 2nd year lateral entry) of an AICTE-approved degree or diploma institution.",
      incomeReq: "Annual family income ≤ ₹8,00,000 from all sources.",
      requiredDocs: [
        "Class 10 & 12 Mark Sheets",
        "Admission Letter from AICTE Institution",
        "Income Certificate (current financial year)",
        "Parent Declaration & Bank Passbook"
      ],
      procedureSteps: [
        "Check institution AICTE approval ID before applying.",
        "Prepare scanned PDFs of mark sheets and income certificate.",
        "Submit application under the AICTE scheme on NSP.",
        "Monitor verification from Head of Institution and AICTE."
      ],
      matchScore: 87,
      matchReason: "Recommended based on your technical degree stream, strong grades, and income eligibility (simulated).",
      matchFactors: ["STEM / Technical", "Female Priority", "₹50k Award"]
    },
    {
      id: 6,
      name: "HDFC Bank Parivartan ECSS Scholarship",
      provider: "HDFC Bank CSR Initiative",
      providerType: "Private",
      category: "Need-Based CSR",
      state: "All India",
      educationLevels: ["Undergraduate", "Postgraduate", "Higher Secondary", "Diploma"],
      maxIncome: 250000,
      minPercentage: 55,
      communities: ["All"],
      gender: "All",
      amount: "₹45,000 / year",
      amountNumeric: 45000,
      deadline: "2027-01-08",
      icon: "bi-building-check",
      eligibilitySummary: "Students with ≥55% marks and family income ≤ ₹2,50,000 facing financial constraints.",
      description:
        "A private CSR education crisis scholarship supporting deserving school, undergraduate, and postgraduate students in India who are experiencing personal or family financial difficulties so their education continues uninterrupted.",
      benefits: [
        "Financial grant ranging from ₹15,000 to ₹45,000 (up to ₹75,000 for select professional degrees).",
        "Open to students across all communities and states.",
        "Simple online document submission and transparent shortlisting."
      ],
      academicReq: "Minimum 55% aggregate in the previous academic year or semester.",
      incomeReq: "Annual family income must be ≤ ₹2,50,000.",
      requiredDocs: [
        "Passport-size Photograph",
        "Previous Year Mark Sheet",
        "Income Proof (Tahsildar / Salary Slip)",
        "Current Academic Year Fee Receipt"
      ],
      procedureSteps: [
        "Complete the online application profile and family income details.",
        "Write a brief statement explaining your educational goals.",
        "Upload clear scans of academic and income documents.",
        "Complete a short telephonic screening if shortlisted."
      ],
      matchScore: 84,
      matchReason: "Recommended based on your family income below ₹2.5L and strong previous academic percentage (simulated).",
      matchFactors: ["Private CSR", "Income ≤ ₹2.5L", "All Streams"]
    },
    {
      id: 7,
      name: "Sitaram Jindal Foundation Scholarship",
      provider: "Sitaram Jindal Foundation",
      providerType: "Private",
      category: "Merit-cum-Means",
      state: "All India",
      educationLevels: ["Undergraduate", "Postgraduate", "Diploma", "ITI", "Higher Secondary"],
      maxIncome: 250000,
      minPercentage: 65,
      communities: ["All"],
      gender: "All",
      amount: "₹38,400 / year",
      amountNumeric: 38400,
      deadline: "2027-03-15",
      icon: "bi-gem",
      eligibilitySummary: "Deserving Indian students with 65%+ marks and family income ≤ ₹2,50,000.",
      description:
        "A long-running philanthropic scholarship supporting school, ITI, diploma, undergraduate, and postgraduate learners across India based on consistent academic performance and verified financial need.",
      benefits: [
        "Monthly stipend up to ₹3,200/month depending on course level.",
        "Additional hostel support for eligible outstation scholars.",
        "Dedicated category relaxations for physically challenged students."
      ],
      academicReq: "Minimum 65% marks for boys and 60% for girls (higher relaxation for select categories).",
      incomeReq: "Annual family income ≤ ₹2,50,000 (₹4,00,000 for salaried parents in select bands).",
      requiredDocs: [
        "SSLC / HSC Mark Sheets",
        "Income Certificate",
        "Hostel Certificate (if applicable)",
        "College Principal Attestation Form"
      ],
      procedureSteps: [
        "Download the official foundation application form.",
        "Obtain Principal/Headmaster verification seal.",
        "Attach self-attested copies of marks and income proofs.",
        "Submit application and monitor communication updates."
      ],
      matchScore: 80,
      matchReason: "Recommended based on your consistent academic score and affordable-income eligibility match (simulated).",
      matchFactors: ["Merit & Need", "Open Renewal", "All India"]
    },
    {
      id: 8,
      name: "ADW Post-Matric Scholarship (SC / ST / SCC)",
      provider: "Adi Dravidar & Tribal Welfare Dept., Tamil Nadu",
      providerType: "Government",
      category: "Community & Welfare",
      state: "Tamil Nadu",
      educationLevels: ["Undergraduate", "Postgraduate", "Diploma", "Higher Secondary"],
      maxIncome: 250000,
      minPercentage: 45,
      communities: ["SC", "ST", "SCC"],
      gender: "All",
      amount: "₹32,000 / year",
      amountNumeric: 32000,
      deadline: "2027-02-18",
      icon: "bi-shield-check",
      eligibilitySummary: "SC/ST/SCC students in Tamil Nadu with annual family income ≤ ₹2,50,000.",
      description:
        "Comprehensive state-and-central funded welfare scholarship ensuring SC, ST, and SC-Converted-Christian students in Tamil Nadu can complete higher education without tuition or maintenance barriers.",
      benefits: [
        "Full compulsory non-refundable tuition fee reimbursement as per govt. norms.",
        "Monthly maintenance allowance for both day scholars and hostellers.",
        "Additional study tour and book grant for select professional courses."
      ],
      academicReq: "Passed qualifying exam and pursuing full-time recognized course.",
      incomeReq: "Annual family income ≤ ₹2,50,000.",
      requiredDocs: [
        "Permanent Community Certificate (SC/ST/SCC)",
        "Income Certificate",
        "Aadhaar Card & Bank Details",
        "Bonafide & Previous Mark Sheet"
      ],
      procedureSteps: [
        "Complete fresh or renewal profile with institution nodal officer.",
        "Verify Aadhaar-seeded bank account status.",
        "Upload community and income certificates.",
        "Track district ADW officer approval and treasury disbursement."
      ],
      matchScore: 72,
      matchReason: "Shown for completeness across Tamil Nadu government welfare programs (simulated score).",
      matchFactors: ["Tamil Nadu", "SC/ST/SCC", "Full Tuition Support"]
    },
    {
      id: 9,
      name: "Reliance Foundation Undergraduate Scholarship",
      provider: "Reliance Foundation",
      providerType: "Private",
      category: "Merit & Leadership",
      state: "All India",
      educationLevels: ["Undergraduate"],
      maxIncome: 1500000,
      minPercentage: 60,
      communities: ["All"],
      gender: "All",
      amount: "₹50,000 / year",
      amountNumeric: 50000,
      deadline: "2027-02-10",
      icon: "bi-lightbulb-fill",
      eligibilitySummary: "1st-year UG students across all streams; household income ≤ ₹15,00,000 (preference ≤ ₹2.5L).",
      description:
        "Awards up to 5,000 meritorious undergraduate scholars annually with financial grants of up to ₹2,00,000 over the degree duration alongside mentorship, workshops, and alumni networking.",
      benefits: [
        "Up to ₹2,00,000 total grant over the entire undergraduate degree.",
        "Leadership mentoring, skill workshops, and peer community access.",
        "Preference given to households with income below ₹2,50,000."
      ],
      academicReq: "Minimum 60% in Class 12 and currently enrolled in a full-time undergraduate degree.",
      incomeReq: "Household income ≤ ₹15,00,000 (strong priority for ≤ ₹2,50,000).",
      requiredDocs: [
        "Class 10 & 12 Mark Sheets",
        "Family Income Proof",
        "College Bonafide Certificate",
        "Aptitude Assessment Completion"
      ],
      procedureSteps: [
        "Submit personal, academic, and household income application online.",
        "Upload required academic and identity certificates.",
        "Complete the online aptitude quiz within the given window.",
        "Await final merit-and-means selection announcement."
      ],
      matchScore: 86,
      matchReason: "Recommended for strong academic profile and priority household income range (simulated).",
      matchFactors: ["Leadership", "Mentorship", "UG Degree"]
    },
    {
      id: 10,
      name: "AICTE Saksham Scholarship (Students with Disabilities)",
      provider: "All India Council for Technical Education (AICTE)",
      providerType: "Government",
      category: "Disability Support",
      state: "All India",
      educationLevels: ["Undergraduate", "Diploma"],
      maxIncome: 800000,
      minPercentage: 50,
      communities: ["All"],
      gender: "All",
      amount: "₹50,000 / year",
      amountNumeric: 50000,
      deadline: "2027-03-05",
      icon: "bi-universal-access",
      eligibilitySummary: "Differently-abled students (≥40% disability) in technical degree/diploma; income ≤ ₹8L.",
      description:
        "Encourages every differently-abled student pursuing technical education in AICTE-approved institutions with dedicated annual assistance for tuition, assistive devices, and learning software.",
      benefits: [
        "₹50,000 per year for each year of study towards tuition and academic needs.",
        "Supports assistive hardware, books, and accessibility tools.",
        "Direct credit via DBT into the student's bank account."
      ],
      academicReq: "Enrolled in an AICTE-approved technical diploma or degree course.",
      incomeReq: "Annual family income ≤ ₹8,00,000.",
      requiredDocs: [
        "Disability Certificate (≥40% from competent authority)",
        "Income Certificate",
        "Class 10 & 12 Mark Sheets",
        "AICTE Institution Admission Letter"
      ],
      procedureSteps: [
        "Keep a valid UDID / Disability Certificate ready in PDF format.",
        "Register on NSP and select the Saksham scheme.",
        "Upload certificates and verify bank details.",
        "Complete institute verification for approval."
      ],
      matchScore: 68,
      matchReason: "Displayed as a relevant central technical scholarship option (simulated; requires disability certificate).",
      matchFactors: ["Disability Support", "AICTE", "₹50k Award"]
    }
  ];

  /* ---- Default Demo Profile, Documents, Saved Items, Notifications & Tracking ---- */
  const DEFAULT_PROFILE = {
    fullName: "Ananya Krishnan",
    dob: "2005-04-18",
    gender: "Female",
    email: "ananya.krishnan@example.edu",
    mobile: "9876543210",
    address: "42, Gandhipuram Cross Cut Road, Peelamedu",
    district: "Coimbatore",
    state: "Tamil Nadu",
    institution: "PSG College of Technology (Demo)",
    course: "B.E. Computer Science",
    educationLevel: "Undergraduate",
    department: "Computer Science & Engineering",
    academicYear: "3rd Year",
    percentage: "88.4",
    schoolInfo: "Government Girls Higher Secondary School, Coimbatore (Class 6–12)",
    annualIncome: "185000",
    parentOccupation: "Small Business / Textiles",
    incomeCategory: "Below ₹2,50,000 (EWS/Priority)",
    community: "BC",
    disabilityStatus: "No",
    otherInfo: "First graduate applicant from family; interested in software engineering & research scholarships.",
    avatarDataUrl: ""
  };

  const DEFAULT_DOCS = {
    income: {
      label: "Income Certificate",
      required: true,
      fileName: "Income_Certificate_2026.pdf",
      fileSize: "412 KB",
      status: "valid",
      message: "Simulated check passed: readable PDF format and file size within limit (demo only).",
      updatedAt: "2026-12-10"
    },
    community: {
      label: "Community Certificate",
      required: true,
      fileName: "Community_Cert_BC.pdf",
      fileSize: "388 KB",
      status: "valid",
      message: "Simulated check passed: supported format and valid document label (demo only).",
      updatedAt: "2026-12-10"
    },
    academic: {
      label: "Academic Certificate",
      required: true,
      fileName: "Semester_Marksheet_2026.pdf",
      fileSize: "524 KB",
      status: "valid",
      message: "Simulated check passed: readable certificate uploaded (demo only).",
      updatedAt: "2026-12-11"
    },
    other: {
      label: "Other Supporting Documents",
      required: false,
      fileName: "First_Graduate_Cert.pdf",
      fileSize: "295 KB",
      status: "valid",
      message: "Optional supporting document attached (demo only).",
      updatedAt: "2026-12-11"
    }
  };

  const DEFAULT_SAVED = [1, 3, 6];

  const DEFAULT_NOTIFICATIONS = [
    {
      id: 101,
      type: "deadline",
      title: "Deadline Approaching: HDFC Parivartan ECSS",
      message: "Only a few weeks left to finalize your application for HDFC Bank Parivartan ECSS Scholarship (due 08 Jan 2027).",
      date: "2026-12-20",
      read: false,
      scholarshipId: 6
    },
    {
      id: 102,
      type: "announcement",
      title: "New Tamil Nadu Scholarship Added",
      message: "Pudhumai Penn Higher Education Assurance Scheme window is open for eligible renewal and fresh UG applicants.",
      date: "2026-12-19",
      read: false,
      scholarshipId: 1
    },
    {
      id: 103,
      type: "verification",
      title: "Simulated Certificate Check Complete",
      message: "Your uploaded Income, Community, and Academic certificates passed frontend format validation (demonstration only).",
      date: "2026-12-17",
      read: false,
      scholarshipId: null
    },
    {
      id: 104,
      type: "eligibility",
      title: "High Match Found: First Graduate Concession",
      message: "Based on your demo academic and income profile, you closely match Tamil Nadu First Graduate Tuition Fee Concession.",
      date: "2026-12-15",
      read: true,
      scholarshipId: 2
    },
    {
      id: 105,
      type: "reminder",
      title: "Complete Your Draft Application",
      message: "Your Central Sector Scheme of Scholarships (CSSS) entry is still saved as a Draft. Review documents before submission.",
      date: "2026-12-12",
      read: true,
      scholarshipId: 4
    },
    {
      id: 106,
      type: "deadline",
      title: "Upcoming: BC / MBC / DNC Post-Matric Renewal",
      message: "Ensure your latest bonafide certificate is ready before the 12 Jan 2027 deadline.",
      date: "2026-12-09",
      read: true,
      scholarshipId: 3
    }
  ];

  const DEFAULT_APPLICATIONS = [
    {
      id: "APP-2026-101",
      scholarshipId: 1,
      scholarshipName: "Pudhumai Penn Higher Education Assurance Scheme",
      provider: "Government of Tamil Nadu",
      applicationDate: "2026-11-28",
      deadline: "2027-01-20",
      status: "Approved",
      lastUpdated: "2026-12-16",
      remarks: "Demo record: Nodal officer approved renewal for 2026–27 academic year."
    },
    {
      id: "APP-2026-102",
      scholarshipId: 2,
      scholarshipName: "Tamil Nadu First Graduate Tuition Fee Concession",
      provider: "DoTE, Tamil Nadu",
      applicationDate: "2026-12-04",
      deadline: "2027-02-05",
      status: "Under Review",
      lastUpdated: "2026-12-18",
      remarks: "Demo record: Institution verification completed; awaiting directorate review."
    },
    {
      id: "APP-2026-103",
      scholarshipId: 3,
      scholarshipName: "BC / MBC / DNC Post-Matric Scholarship",
      provider: "BC, MBC & MW Dept., TN",
      applicationDate: "2026-12-09",
      deadline: "2027-01-12",
      status: "Submitted",
      lastUpdated: "2026-12-10",
      remarks: "Demo record: Application submitted with income and community certificates."
    },
    {
      id: "APP-2026-104",
      scholarshipId: 4,
      scholarshipName: "Central Sector Scheme of Scholarships (CSSS)",
      provider: "Ministry of Education, GoI",
      applicationDate: "2026-12-14",
      deadline: "2027-02-28",
      status: "Draft",
      lastUpdated: "2026-12-14",
      remarks: "Demo record: Saved as draft — review Class 12 percentile details before submitting."
    },
    {
      id: "APP-2026-105",
      scholarshipId: 7,
      scholarshipName: "Sitaram Jindal Foundation Scholarship",
      provider: "Sitaram Jindal Foundation",
      applicationDate: "2026-10-12",
      deadline: "2027-03-15",
      status: "Rejected",
      lastUpdated: "2026-11-22",
      remarks: "Demo record: Attestation signature was missing on the uploaded form."
    }
  ];

  /* ---- Contextual Help Guides for All 10 Pages ---- */
  const HELP_CONTENT = {
    home: {
      title: "Welcome to SCHONO",
      subtitle: "Getting started on the Home Page",
      intro: "SCHONO helps students in Tamil Nadu and across India discover matching scholarships, understand eligibility, and track every application in one calm, organized workspace.",
      steps: [
        "Click Get Started or Login in the top navigation bar to enter the frontend demonstration flow.",
        "Explore the Features and How It Works sections to see how discovery, eligibility checking, and deadline alerts fit together.",
        "Use the Scholarships link to jump straight into searching sample Tamil Nadu and central scholarships."
      ]
    },
    login: {
      title: "Login & Sign Up Help",
      subtitle: "Frontend authentication demonstration",
      intro: "Switch smoothly between Login, Sign Up, and Forgot Password views. All checks run in your browser for demonstration purposes only.",
      steps: [
        "Use the Login / Sign Up toggle tabs to switch forms without reloading the page.",
        "Click the eye icon inside any password field to show or hide what you typed.",
        "Fill in valid sample details and submit to proceed to Student Details (Sign Up) or Student Dashboard (Login)."
      ]
    },
    student_details: {
      title: "Student Details & Certificate Upload",
      subtitle: "How to complete registration and upload documents",
      intro: "Fill out your personal, academic, financial, and additional information step by step. You can navigate across steps and test the simulated certificate verification workflow.",
      steps: [
        "Complete Personal, Academic, Financial, and Additional details — required fields are validated before advancing.",
        "In the Document Upload step, select PDF, JPG, or PNG files (≤ 5 MB). Files named with words like 'invalid', 'corrupt', or 'fake' or unsupported types trigger a simulated invalid result.",
        "The Continue button unlocks only after all three required certificates (Income, Community, Academic) show a Valid simulated status."
      ]
    },
    dashboard: {
      title: "Student Dashboard Guide",
      subtitle: "Overview of your scholarship workspace",
      intro: "Your Dashboard brings together profile readiness, matching scholarships, saved count, upcoming deadlines, application statuses, and recent alerts.",
      steps: [
        "Use the left sidebar (or menu button on mobile) to jump between all portal modules.",
        "Click Quick Actions to immediately search scholarships, check recommendations, or update your profile.",
        "Bookmark any recommended scholarship card directly from the Dashboard to add it to Saved Scholarships."
      ]
    },
    profile: {
      title: "My Profile Management",
      subtitle: "Viewing and editing student details",
      intro: "Review your personal, academic, financial, and uploaded document records. Click Edit Profile to make changes and save them to browser storage.",
      steps: [
        "Click Edit Profile to unlock personal, academic, financial, and additional form fields.",
        "Use the camera icon on your profile avatar to preview a new profile image locally.",
        "Click Save Changes to update your profile across the Dashboard, Sidebar, and Eligibility Checker (demo persistence via localStorage)."
      ]
    },
    scholarship_search: {
      title: "Scholarship Search & Filters",
      subtitle: "How to narrow down opportunities",
      intro: "Search sample government and private scholarships by keyword, category, type, state, education level, family income, and deadline window.",
      steps: [
        "Type a scholarship name, provider, or keyword in the search bar to filter instantly.",
        "Combine Government/Private, State, Education Level, Income, and Deadline filters — active filters appear as removable chips.",
        "Click Save to bookmark a scholarship or View Details to inspect full requirements and run the Eligibility Checker."
      ]
    },
    scholarship_details: {
      title: "Scholarship Details & Eligibility",
      subtitle: "Understanding criteria and sample eligibility checks",
      intro: "Read the complete scholarship overview, benefits, required documents, and application procedure, then test your fit using the interactive Eligibility Checker.",
      steps: [
        "The Eligibility Checker pre-fills your student profile values from localStorage; adjust any field to run 'what-if' checks.",
        "Possible outcomes are Eligible, Not Eligible, or More Information Required based on transparent sample frontend rules.",
        "Click Apply Now to add a demonstration Draft/Submitted entry to Application Tracking, or Save Scholarship to bookmark it."
      ]
    },
    recommendations: {
      title: "AI Recommendations Guide",
      subtitle: "Understanding simulated scholarship matching and ranking",
      intro: "Scholarships are ranked with illustrative match percentages and plain-language explanations to show how personalized recommendations will appear once connected to an AI backend.",
      steps: [
        "Cards are ordered by simulated Match % and ranked (#1, #2, #3...) based on sample rules comparing income, academics, state, and course.",
        "Read the highlighted explanation box beneath each card to see why it was recommended.",
        "Sort by Match %, Highest Amount, or Earliest Deadline, and save promising schemes directly."
      ]
    },
    saved_scholarships: {
      title: "Saved Scholarships Help",
      subtitle: "Managing your bookmarked opportunities",
      intro: "Keep shortlisted scholarships in one place so you never lose track of amounts, eligibility summaries, or approaching deadlines.",
      steps: [
        "Use the search box to filter your saved list by title, provider, or category.",
        "Click Remove from Saved to open a confirmation dialog before removing an item.",
        "If your list becomes empty, use the Explore Scholarships button to discover and save more opportunities."
      ]
    },
    notifications_tracking: {
      title: "Notifications & Application Tracking",
      subtitle: "Explaining alerts and application statuses",
      intro: "Switch between Notifications (announcements, deadlines, reminders, verification, eligibility updates) and Application Tracking to manage your progress.",
      steps: [
        "Use filter pills in Notifications to view specific alert types, mark individual items as read, or mark all as read.",
        "In Application Tracking, click any status KPI card (Draft, Submitted, Under Review, Approved, Rejected) or use the dropdown and search bar to filter applications.",
        "Click Details on any application row to view its progress timeline and demonstration remarks."
      ]
    }
  };

  /* ---- Safe localStorage Helpers ---- */
  function readStore(key, fallback) {
    try {
      const raw = window.localStorage.getItem(key);
      if (!raw) return cloneValue(fallback);
      return JSON.parse(raw);
    } catch (e) {
      return cloneValue(fallback);
    }
  }

  function writeStore(key, value) {
    try {
      window.localStorage.setItem(key, JSON.stringify(value));
    } catch (e) {
      // Ignore quota or storage restriction issues in demo mode
    }
  }

  function cloneValue(val) {
    return JSON.parse(JSON.stringify(val));
  }

  /* ---- Formatting Helpers ---- */
  function escapeHtml(str) {
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatCurrency(num) {
    const n = Number(num) || 0;
    return "₹" + n.toLocaleString("en-IN");
  }

  function formatDate(isoStr) {
    if (!isoStr) return "—";
    const d = new Date(isoStr + (isoStr.length === 10 ? "T00:00:00" : ""));
    if (Number.isNaN(d.getTime())) return isoStr;
    return d.toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });
  }

  function daysUntil(isoStr) {
    if (!isoStr) return null;
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    const target = new Date(isoStr + "T00:00:00");
    if (Number.isNaN(target.getTime())) return null;
    return Math.ceil((target - today) / (1000 * 60 * 60 * 24));
  }

  function getInitials(name) {
    const parts = String(name || "ST").trim().split(/\s+/).filter(Boolean);
    if (!parts.length) return "ST";
    if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
    return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
  }

  function getScholarshipById(id) {
    const numericId = Number(id);
    return SCHOLARSHIPS.find(function (s) { return s.id === numericId; }) || null;
  }

  function getScholarshipDetailUrl(id) {
    const base = (window.SCHONO_URLS && window.SCHONO_URLS.scholarshipSearch) || "/scholarships/";
    return base + encodeURIComponent(String(id)) + "/";
  }

  /* ---- Data Accessors ---- */
  function getProfile() {
    return Object.assign({}, DEFAULT_PROFILE, readStore(STORAGE_KEYS.profile, DEFAULT_PROFILE));
  }

  function saveProfile(updated) {
    const next = Object.assign({}, getProfile(), updated);
    writeStore(STORAGE_KEYS.profile, next);
    syncShellUI();
    return next;
  }

  function getDocuments() {
    const saved = readStore(STORAGE_KEYS.docs, DEFAULT_DOCS);
    return Object.assign({}, cloneValue(DEFAULT_DOCS), saved);
  }

  function saveDocuments(docs) {
    writeStore(STORAGE_KEYS.docs, docs);
  }

  function getSavedIds() {
    const list = readStore(STORAGE_KEYS.saved, DEFAULT_SAVED);
    return Array.isArray(list) ? list.map(Number) : cloneValue(DEFAULT_SAVED);
  }

  function isSaved(id) {
    return getSavedIds().includes(Number(id));
  }

  function toggleSaved(id) {
    const numericId = Number(id);
    let ids = getSavedIds();
    let nowSaved = false;
    if (ids.includes(numericId)) {
      ids = ids.filter(function (x) { return x !== numericId; });
      nowSaved = false;
    } else {
      ids.unshift(numericId);
      nowSaved = true;
    }
    writeStore(STORAGE_KEYS.saved, ids);
    syncShellUI();
    return nowSaved;
  }

  function removeSaved(id) {
    const numericId = Number(id);
    const ids = getSavedIds().filter(function (x) { return x !== numericId; });
    writeStore(STORAGE_KEYS.saved, ids);
    syncShellUI();
    return ids;
  }

  function getNotifications() {
    const list = readStore(STORAGE_KEYS.notifications, DEFAULT_NOTIFICATIONS);
    return Array.isArray(list) ? list : cloneValue(DEFAULT_NOTIFICATIONS);
  }

  function saveNotifications(list) {
    writeStore(STORAGE_KEYS.notifications, list);
    syncShellUI();
  }

  function getUnreadCount() {
    return getNotifications().filter(function (n) { return !n.read; }).length;
  }

  function markNotificationRead(id) {
    const list = getNotifications().map(function (n) {
      if (Number(n.id) === Number(id)) return Object.assign({}, n, { read: true });
      return n;
    });
    saveNotifications(list);
  }

  function markAllNotificationsRead() {
    const list = getNotifications().map(function (n) {
      return Object.assign({}, n, { read: true });
    });
    saveNotifications(list);
  }

  function getApplications() {
    const list = readStore(STORAGE_KEYS.applications, DEFAULT_APPLICATIONS);
    return Array.isArray(list) ? list : cloneValue(DEFAULT_APPLICATIONS);
  }

  function addOrUpdateApplication(scholarshipId, status, remarks) {
    const sch = getScholarshipById(scholarshipId);
    if (!sch) return null;
    const apps = getApplications();
    const todayIso = new Date().toISOString().slice(0, 10);
    const existingIdx = apps.findIndex(function (a) { return Number(a.scholarshipId) === Number(scholarshipId); });
    let entry;
    if (existingIdx >= 0) {
      entry = Object.assign({}, apps[existingIdx], {
        status: status || apps[existingIdx].status,
        lastUpdated: todayIso,
        remarks: remarks || apps[existingIdx].remarks
      });
      apps[existingIdx] = entry;
    } else {
      entry = {
        id: "APP-2026-" + (200 + Math.floor(Math.random() * 799)),
        scholarshipId: sch.id,
        scholarshipName: sch.name,
        provider: sch.provider,
        applicationDate: todayIso,
        deadline: sch.deadline,
        status: status || "Draft",
        lastUpdated: todayIso,
        remarks: remarks || "Demo entry created from Scholarship Details page."
      };
      apps.unshift(entry);
    }
    writeStore(STORAGE_KEYS.applications, apps);
    return entry;
  }

  /* ---- Toast Notification Helper ---- */
  function showToast(message, type) {
    const container = document.getElementById("schonoToastContainer");
    if (!container) return;
    const kind = type || "info";
    const iconMap = {
      success: "bi-check-circle-fill text-success",
      error: "bi-exclamation-octagon-fill text-danger",
      warning: "bi-exclamation-triangle-fill text-warning",
      info: "bi-info-circle-fill text-primary-schono"
    };
    const toast = document.createElement("div");
    toast.className = "schono-toast " + kind;
    toast.setAttribute("role", "status");
    toast.innerHTML =
      '<i class="bi ' + (iconMap[kind] || iconMap.info) + ' fs-5 mt-1 flex-shrink-0"></i>' +
      '<div class="flex-grow-1">' + escapeHtml(message) + '</div>' +
      '<button type="button" class="btn-close btn-close-sm ms-1" aria-label="Close" style="font-size:0.7rem;"></button>';
    container.appendChild(toast);

    const removeToast = function () {
      toast.style.opacity = "0";
      toast.style.transform = "translateY(8px)";
      setTimeout(function () { toast.remove(); }, 200);
    };
    toast.querySelector(".btn-close").addEventListener("click", removeToast);
    setTimeout(removeToast, 3800);
  }

  /* ---- Contextual Help Modal Population ---- */
  function populateHelpModal(pageId) {
    const data = HELP_CONTENT[pageId] || HELP_CONTENT.home;
    const titleEl = document.getElementById("schonoHelpModalLabel");
    const subEl = document.getElementById("schonoHelpSubtitle");
    const introEl = document.getElementById("schonoHelpIntro");
    const stepsEl = document.getElementById("schonoHelpSteps");
    if (!titleEl || !stepsEl) return;

    titleEl.textContent = data.title;
    if (subEl) subEl.textContent = data.subtitle;
    if (introEl) introEl.textContent = data.intro;
    stepsEl.innerHTML = data.steps.map(function (step, idx) {
      return (
        '<div class="help-step-card">' +
          '<span class="help-step-num">' + (idx + 1) + '</span>' +
          '<div class="small">' + escapeHtml(step) + '</div>' +
        '</div>'
      );
    }).join("");
  }

  /* ---- Sync Reusable Sidebar & Topbar UI ---- */
  function syncShellUI() {
    // On Django-rendered authenticated pages, the server-rendered notification
    // badges and list are authoritative: never overwrite them with demo data.
    if (document.body && document.body.dataset.serverNotifications === "1") {
      const serverDashboard = window.SCHONO_DASHBOARD;
      if (serverDashboard && typeof serverDashboard === "object") {
        const savedBadge = document.getElementById("sidebarSavedCount");
        if (savedBadge) savedBadge.textContent = String(Number(serverDashboard.savedCount) || 0);
      }
      return;
    }

    const profile = getProfile();
    const firstName = (profile.fullName || "Student").trim().split(/\s+/)[0];
    const initials = getInitials(profile.fullName);

    document.querySelectorAll(".js-student-name").forEach(function (el) {
      el.textContent = profile.fullName || "Student";
    });
    document.querySelectorAll(".js-student-first-name").forEach(function (el) {
      el.textContent = firstName;
    });
    document.querySelectorAll(".js-student-avatar").forEach(function (el) {
      if (profile.avatarDataUrl) {
        el.innerHTML = '<img src="' + escapeHtml(profile.avatarDataUrl) + '" alt="Student profile photo">';
      } else {
        el.textContent = initials;
      }
    });

    const courseEl = document.getElementById("sidebarStudentCourse");
    if (courseEl) courseEl.textContent = profile.course || "Student";

    const emailEl = document.getElementById("topbarStudentEmail");
    if (emailEl) emailEl.textContent = profile.email || "";

    const savedCount = getSavedIds().length;
    const savedBadge = document.getElementById("sidebarSavedCount");
    if (savedBadge) savedBadge.textContent = String(savedCount);

    const unreadCount = getUnreadCount();
    const notifBadgeSidebar = document.getElementById("sidebarNotifCount");
    if (notifBadgeSidebar) {
      notifBadgeSidebar.textContent = String(unreadCount);
      notifBadgeSidebar.style.display = unreadCount > 0 ? "inline-flex" : "none";
    }
    const notifBadgeTopbar = document.getElementById("topbarNotifBadge");
    if (notifBadgeTopbar) {
      notifBadgeTopbar.textContent = String(unreadCount);
      notifBadgeTopbar.style.display = unreadCount > 0 ? "inline-flex" : "none";
    }

    const notifList = document.getElementById("topbarNotifList");
    if (notifList) {
      const items = getNotifications().slice(0, 4);
      if (!items.length) {
        notifList.innerHTML = '<div class="p-3 text-center small text-muted-schono">No notifications yet.</div>';
      } else {
        const notifUrl = (window.SCHONO_URLS && window.SCHONO_URLS.notifications) || "/notifications/";
        notifList.innerHTML = items.map(function (n) {
          return (
            '<a href="' + notifUrl + '" class="dropdown-notif-item text-decoration-none ' + (n.read ? "" : "unread") + '">' +
              '<div class="d-flex align-items-start justify-content-between gap-2">' +
                '<div class="fw-semibold small text-dark">' + escapeHtml(n.title) + '</div>' +
                (n.read ? "" : '<span class="rounded-circle bg-primary-schono flex-shrink-0 mt-1" style="width:7px;height:7px;"></span>') +
              '</div>' +
              '<div class="text-muted-schono mt-1" style="font-size:0.76rem;line-height:1.35;">' + escapeHtml(n.message) + '</div>' +
            '</a>'
          );
        }).join("");
      }
    }
  }

  /* ---- Responsive Sidebar Toggle ---- */
  function initSidebarToggle() {
    const sidebar = document.getElementById("appSidebar");
    const backdrop = document.getElementById("sidebarBackdrop");
    const toggleBtn = document.getElementById("sidebarToggleBtn");
    const closeBtn = document.getElementById("sidebarCloseBtn");
    if (!sidebar || !backdrop) return;

    const open = function () {
      sidebar.classList.add("open");
      backdrop.classList.add("show");
      document.body.style.overflow = "hidden";
    };
    const close = function () {
      sidebar.classList.remove("open");
      backdrop.classList.remove("show");
      document.body.style.overflow = "";
    };

    if (toggleBtn) toggleBtn.addEventListener("click", open);
    if (closeBtn) closeBtn.addEventListener("click", close);
    backdrop.addEventListener("click", close);
    window.addEventListener("resize", function () {
      if (window.innerWidth >= 992) close();
    });
  }

  /* ---- Shared Scholarship Card Renderer ---- */
  function renderScholarshipCard(sch, opts) {
    const options = opts || {};
    const saved = isSaved(sch.id);
    const days = daysUntil(sch.deadline);
    const dueBadgeClass = days !== null && days <= 30 ? "badge-warning-soft" : "badge-neutral-soft";
    const typeClass = sch.providerType === "Government" ? "badge-primary-soft" : "badge-secondary-soft";
    const detailUrl = getScholarshipDetailUrl(sch.id);

    return (
      '<article class="scholarship-card">' +
        '<div class="d-flex align-items-start justify-content-between gap-2 mb-3">' +
          '<div class="d-flex align-items-center gap-2">' +
            '<div class="scholarship-icon-box"><i class="bi ' + escapeHtml(sch.icon || "bi-award") + '"></i></div>' +
            '<span class="schono-badge ' + typeClass + '">' + escapeHtml(sch.providerType) + '</span>' +
          '</div>' +
          '<span class="schono-badge ' + dueBadgeClass + '"><i class="bi bi-calendar-event"></i> ' + escapeHtml(formatDate(sch.deadline)) + '</span>' +
        '</div>' +
        '<h3 class="h6 fw-bold mb-1">' + escapeHtml(sch.name) + '</h3>' +
        '<div class="small text-muted-schono mb-2"><i class="bi bi-building me-1"></i>' + escapeHtml(sch.provider) + '</div>' +
        (options.compact ? "" : '<p class="small text-muted-schono mb-3 flex-grow-1">' + escapeHtml(sch.description) + '</p>') +
        '<div class="bg-cream rounded-3 p-2 px-3 mb-3 border" style="border-color: var(--schono-border) !important;">' +
          '<div class="d-flex align-items-center justify-content-between gap-2 flex-wrap">' +
            '<span class="scholarship-amount">' + escapeHtml(sch.amount) + '</span>' +
            '<span class="small text-muted-schono"><i class="bi bi-geo-alt"></i> ' + escapeHtml(sch.state) + '</span>' +
          '</div>' +
          '<div class="text-muted-schono mt-1" style="font-size:0.78rem;">' + escapeHtml(sch.eligibilitySummary) + '</div>' +
        '</div>' +
        '<div class="d-flex align-items-center gap-2 mt-auto flex-wrap">' +
          '<a href="' + detailUrl + '" class="btn btn-schono-primary btn-sm flex-grow-1"><i class="bi bi-eye"></i> View Details</a>' +
          '<button type="button" class="btn-save-toggle js-save-scholarship ' + (saved ? "saved" : "") + '" data-id="' + sch.id + '" aria-pressed="' + saved + '">' +
            '<i class="bi ' + (saved ? "bi-bookmark-fill" : "bi-bookmark") + '"></i> ' +
            '<span>' + (saved ? "Saved" : "Save") + '</span>' +
          '</button>' +
        '</div>' +
      '</article>'
    );
  }

  /* ---- Delegate Global Save Button Clicks ---- */
  function initGlobalSaveDelegation() {
    document.addEventListener("click", function (event) {
      const btn = event.target.closest(".js-save-scholarship");
      if (!btn) return;
      const id = Number(btn.getAttribute("data-id"));
      const sch = getScholarshipById(id);
      if (!sch) return;
      const nowSaved = toggleSaved(id);
      document.querySelectorAll('.js-save-scholarship[data-id="' + id + '"]').forEach(function (el) {
        el.classList.toggle("saved", nowSaved);
        el.setAttribute("aria-pressed", String(nowSaved));
        const icon = el.querySelector("i");
        const label = el.querySelector("span");
        if (icon) icon.className = "bi " + (nowSaved ? "bi-bookmark-fill" : "bi-bookmark");
        if (label) label.textContent = nowSaved ? "Saved" : "Save";
      });
      showToast(
        nowSaved
          ? 'Saved "' + sch.name + '" to your shortlist.'
          : 'Removed "' + sch.name + '" from Saved Scholarships.',
        nowSaved ? "success" : "info"
      );
      document.dispatchEvent(new CustomEvent("schono:saved-updated", { detail: { id: id, saved: nowSaved } }));
    });
  }

  /* ---- Expose Public Namespace ---- */
  window.SCHONO = {
    SCHOLARSHIPS: SCHOLARSHIPS,
    STORAGE_KEYS: STORAGE_KEYS,
    escapeHtml: escapeHtml,
    formatCurrency: formatCurrency,
    formatDate: formatDate,
    daysUntil: daysUntil,
    getInitials: getInitials,
    getScholarshipById: getScholarshipById,
    getScholarshipDetailUrl: getScholarshipDetailUrl,
    getProfile: getProfile,
    saveProfile: saveProfile,
    getDocuments: getDocuments,
    saveDocuments: saveDocuments,
    getSavedIds: getSavedIds,
    isSaved: isSaved,
    toggleSaved: toggleSaved,
    removeSaved: removeSaved,
    getNotifications: getNotifications,
    saveNotifications: saveNotifications,
    getUnreadCount: getUnreadCount,
    markNotificationRead: markNotificationRead,
    markAllNotificationsRead: markAllNotificationsRead,
    getApplications: getApplications,
    addOrUpdateApplication: addOrUpdateApplication,
    showToast: showToast,
    syncShellUI: syncShellUI,
    renderScholarshipCard: renderScholarshipCard
  };

  /* ---- Initialize on DOM Ready ---- */
  document.addEventListener("DOMContentLoaded", function () {
    const pageId = window.SCHONO_PAGE_ID || document.body.getAttribute("data-page-id") || "home";
    populateHelpModal(pageId);
    initSidebarToggle();
    initGlobalSaveDelegation();
    syncShellUI();

    const markAllBtn = document.getElementById("topbarMarkAllRead");
    const serverNotifications = Boolean(
      document.body && document.body.dataset.serverNotifications === "1"
    );
    if (markAllBtn && !serverNotifications) {
      markAllBtn.addEventListener("click", function (e) {
        e.preventDefault();
        markAllNotificationsRead();
        showToast("All notifications marked as read.", "success");
        document.dispatchEvent(new CustomEvent("schono:notifications-updated"));
      });
    }

    const logoutBtn = document.getElementById("confirmLogoutBtn");
    if (logoutBtn) {
      logoutBtn.addEventListener("click", function () {
        try {
          window.localStorage.removeItem(STORAGE_KEYS.authUser);
        } catch (err) {
          // Ignore storage error
        }
      });
    }
  });
})();
