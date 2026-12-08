
import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
from datetime import date, timedelta

DB = "taxflow.db"

st.set_page_config(
    page_title="TaxFlow CRM",
    page_icon="🧾",
    layout="wide"
)

# ---------------- DATABASE ----------------

def conn():
    c = sqlite3.connect(DB, check_same_thread=False)
    c.execute("PRAGMA foreign_keys=ON")
    return c


def init_db():
    with conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS clients(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            type TEXT,
            phone TEXT,
            email TEXT,
            service TEXT,
            status TEXT DEFAULT 'Active',
            created TEXT
        );

        CREATE TABLE IF NOT EXISTS leads(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT,
            email TEXT,
            service TEXT,
            source TEXT,
            stage TEXT,
            followup TEXT,
            fee REAL,
            notes TEXT
        );

        CREATE TABLE IF NOT EXISTS assignments(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER,
            service TEXT,
            period TEXT,
            due TEXT,
            assignee TEXT,
            priority TEXT,
            status TEXT
        );

        CREATE TABLE IF NOT EXISTS documents(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER,
            title TEXT,
            status TEXT,
            due TEXT
        );

        CREATE TABLE IF NOT EXISTS tasks(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            client_id INTEGER,
            assignee TEXT,
            priority TEXT,
            due TEXT,
            status TEXT
        );

        CREATE TABLE IF NOT EXISTS invoices(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            number TEXT UNIQUE,
            client_id INTEGER,
            description TEXT,
            issue TEXT,
            due TEXT,
            total REAL
        );

        CREATE TABLE IF NOT EXISTS payments(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER,
            amount REAL,
            paid_on TEXT
        );
        """)

        count = c.execute(
            "SELECT COUNT(*) FROM clients"
        ).fetchone()[0]

        if count == 0:
            today = date.today()

            clients = [
                ("Aarav Mehta", "Individual", "9876543210",
                 "aarav@example.com", "GST Support", "Active", today.isoformat()),

                ("Nisha Shah", "Individual", "9820012345",
                 "nisha@example.com", "ITR Preparation", "Active", today.isoformat()),

                ("BluePeak Traders", "Business", "9811122233",
                 "accounts@bluepeak.example", "Bookkeeping", "Active", today.isoformat()),

                ("Rohan Patil", "Individual", "9898989898",
                 "rohan@example.com", "ITR Preparation", "Onboarding", today.isoformat()),

                ("Sunrise Foods", "Business", "9765432109",
                 "finance@sunrise.example", "GST Support", "Active", today.isoformat())
            ]

            c.executemany("""
                INSERT INTO clients
                (name,type,phone,email,service,status,created)
                VALUES(?,?,?,?,?,?,?)
            """, clients)

            leads = [
                ("Kavya Desai", "9000011111", "kavya@example.com",
                 "ITR Preparation", "Referral", "Qualified",
                 (today + timedelta(days=1)).isoformat(), 4500,
                 "Needs document checklist"),

                ("Metro Hardware", "9000022222", "office@metro.example",
                 "GST Support", "Website", "Contacted",
                 (today + timedelta(days=2)).isoformat(), 9000,
                 "Introductory call completed"),

                ("Dev Kulkarni", "9000033333", "dev@example.com",
                 "Bookkeeping", "Walk-in", "New",
                 today.isoformat(), 6000, "New enquiry")
            ]

            c.executemany("""
                INSERT INTO leads
                (name,phone,email,service,source,stage,followup,fee,notes)
                VALUES(?,?,?,?,?,?,?,?,?)
            """, leads)

            c.executemany("""
                INSERT INTO assignments
                (client_id,service,period,due,assignee,priority,status)
                VALUES(?,?,?,?,?,?,?)
            """, [
                (1, "GST Return", "Nov 2026",
                 (today + timedelta(days=2)).isoformat(),
                 "Priya", "High", "In Progress"),

                (2, "ITR Preparation", "FY 2025-26",
                 (today - timedelta(days=2)).isoformat(),
                 "Rahul", "Medium", "Pending Review"),

                (3, "Bookkeeping", "Nov 2026",
                 (today + timedelta(days=6)).isoformat(),
                 "Priya", "Medium", "Documents Requested"),

                (5, "GST Reconciliation", "Nov 2026",
                 (today + timedelta(days=1)).isoformat(),
                 "Amit", "High", "In Progress")
            ])

            c.executemany("""
                INSERT INTO documents
                (client_id,title,status,due)
                VALUES(?,?,?,?)
            """, [
                (1, "Sales summary", "Requested",
                 (today + timedelta(days=1)).isoformat()),

                (2, "Form 16", "Received", today.isoformat()),

                (3, "Bank statement", "Requested",
                 (today + timedelta(days=3)).isoformat()),

                (5, "Purchase register", "Reviewed", today.isoformat())
            ])

            c.executemany("""
                INSERT INTO tasks
                (title,client_id,assignee,priority,due,status)
                VALUES(?,?,?,?,?,?)
            """, [
                ("Call client for missing documents", 1,
                 "Priya", "High", today.isoformat(), "Open"),

                ("Review ITR working papers", 2,
                 "Rahul", "Medium",
                 (today + timedelta(days=1)).isoformat(), "In Progress"),

                ("Send monthly records reminder", 3,
                 "Amit", "Low",
                 (today + timedelta(days=3)).isoformat(), "Open")
            ])

            c.execute("""
                INSERT INTO invoices
                (number,client_id,description,issue,due,total)
                VALUES(?,?,?,?,?,?)
            """, (
                "TF-2026-001", 1, "GST monthly support",
                today.isoformat(),
                (today + timedelta(days=10)).isoformat(),
                12000
            ))

            c.execute("""
                INSERT INTO invoices
                (number,client_id,description,issue,due,total)
                VALUES(?,?,?,?,?,?)
            """, (
                "TF-2026-002", 2, "ITR preparation",
                today.isoformat(),
                (today + timedelta(days=5)).isoformat(),
                6500
            ))

            c.execute("""
                INSERT INTO payments
                (invoice_id,amount,paid_on)
                VALUES(?,?,?)
            """, (1, 5000, today.isoformat()))


def df(query, params=()):
    with conn() as c:
        return pd.read_sql_query(query, c, params=params)


def execute(query, params=()):
    with conn() as c:
        c.execute(query, params)
        c.commit()


def money(x):
    return "₹{:,.0f}".format(float(x or 0))


def kpi(label, value, note=""):
    st.markdown(f"""
    <div class="kpi">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}</div>
        <div class="kpi-note">{note}</div>
    </div>
    """, unsafe_allow_html=True)


def header(title, subtitle):
    st.markdown(f"""
    <div class="hero">
        <h1>{title}</h1>
        <p>{subtitle}</p>
    </div>
    """, unsafe_allow_html=True)


# ---------------- DESIGN ----------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background: #F5F7FB;
}

section[data-testid="stSidebar"] {
    background: #14243A;
}

section[data-testid="stSidebar"] * {
    color: #EAF0F8 !important;
}

.block-container {
    padding-top: 1.5rem;
    max-width: 1500px;
}

.hero {
    background: linear-gradient(115deg,#14243A,#233F62);
    padding: 25px 30px;
    border-radius: 18px;
    color: white;
    margin-bottom: 22px;
}

.hero h1 {
    font-size: 30px;
    margin: 0;
    color: white;
}

.hero p {
    color: #D5E1F0;
    margin-top: 6px;
}

.kpi {
    background: white;
    border: 1px solid #E8EDF5;
    border-radius: 15px;
    padding: 17px 19px;
    min-height: 112px;
}

.kpi-label {
    color: #69788D;
    font-size: 13px;
    font-weight: 600;
}

.kpi-value {
    font-size: 27px;
    font-weight: 700;
    color: #172A43;
    margin-top: 6px;
}

.kpi-note {
    font-size: 12px;
    color: #8190A4;
    margin-top: 2px;
}

.section-title {
    font-size: 19px;
    font-weight: 700;
    color: #172A43;
    margin: 8px 0 12px 0;
}

div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #E8EDF5;
    padding: 15px;
    border-radius: 14px;
}

.stButton>button {
    border-radius: 9px;
    font-weight: 600;
}

div[data-testid="stForm"] {
    background: white;
    padding: 18px;
    border: 1px solid #E8EDF5;
    border-radius: 14px;
}

.small-muted {
    color: #77869A;
    font-size: 12px;
}
</style>
""", unsafe_allow_html=True)


# ---------------- START APPLICATION ----------------

init_db()

with st.sidebar:
    st.markdown("## 🧾 TaxFlow")
    st.caption("CLIENT & COMPLIANCE WORKSPACE")

    page = st.radio(
        "WORKSPACE",
        [
            "Dashboard",
            "Leads",
            "Clients",
            "Compliance",
            "Documents",
            "Tasks",
            "Billing",
            "Reports"
        ]
    )

    st.divider()
    st.markdown("**TaxFlow CRM**")
    st.caption("Local demonstration prototype · v1.0")
    st.caption("Sample data is fictional.")

today = date.today()

clients = df("""
    SELECT * FROM clients
    WHERE status != 'Archived'
    ORDER BY id DESC
""")

client_options = {
    f"{r['name']} · CL-{r['id']:03d}": int(r['id'])
    for _, r in clients.iterrows()
}


# ---------------- DASHBOARD ----------------

if page == "Dashboard":

    header(
        "Good afternoon 👋",
        "Here’s your consultancy at a glance. Keep client work moving with one clear view."
    )

    a = df("""
        SELECT COUNT(*) n FROM clients
        WHERE status='Active'
    """).iloc[0, 0]

    l = df("""
        SELECT COUNT(*) n FROM leads
        WHERE stage NOT IN ('Won','Lost')
    """).iloc[0, 0]

    overdue = df("""
        SELECT COUNT(*) n FROM assignments
        WHERE due < ? AND status!='Completed'
    """, (today.isoformat(),)).iloc[0, 0]

    outstanding = df("""
        SELECT COALESCE(
            SUM(i.total-COALESCE(p.paid,0)),0
        ) amount
        FROM invoices i
        LEFT JOIN (
            SELECT invoice_id,SUM(amount) paid
            FROM payments GROUP BY invoice_id
        ) p ON i.id=p.invoice_id
    """).iloc[0, 0]

    cols = st.columns(4)

    values = [
        ("ACTIVE CLIENTS", a, "Current client portfolio"),
        ("OPEN LEADS", l, "Enquiries in pipeline"),
        ("OVERDUE WORK", overdue, "Internal target dates"),
        ("OUTSTANDING", money(outstanding), "Invoice balance due")
    ]

    for col, (lab, val, note) in zip(cols, values):
        with col:
            kpi(lab, val, note)

    st.write("")

    left, right = st.columns([1.35, 1])

    with left:
        st.markdown(
            '<div class="section-title">Compliance workload</div>',
            unsafe_allow_html=True
        )

        adf = df("""
            SELECT status,COUNT(*) count
            FROM assignments GROUP BY status
        """)

        if len(adf):
            st.plotly_chart(
                px.pie(
                    adf,
                    names="status",
                    values="count",
                    hole=.62
                ),
                use_container_width=True
            )
        else:
            st.info("No assignments yet.")

    with right:
        st.markdown(
            '<div class="section-title">Priority attention</div>',
            unsafe_allow_html=True
        )

        queue = df("""
            SELECT a.service,c.name client,a.due,
                   a.status,a.priority
            FROM assignments a
            LEFT JOIN clients c ON c.id=a.client_id
            WHERE a.status!='Completed'
            ORDER BY a.due LIMIT 6
        """)

        if len(queue):
            for _, r in queue.iterrows():
                late = r["due"] and r["due"] < today.isoformat()

                st.markdown(
                    f"**{r['client']}** · {r['service']}  \n"
                    f"<small>{r['status']} · Due {r['due']} · "
                    f"{'Overdue' if late else r['priority']+' priority'}</small>",
                    unsafe_allow_html=True
                )
                st.divider()
        else:
            st.success("No pending assignments.")

    st.markdown(
        '<div class="section-title">Recent clients</div>',
        unsafe_allow_html=True
    )

    st.dataframe(
        clients[["id", "name", "type", "service", "status"]].rename(
            columns={
                "id": "Client ID",
                "name": "Client",
                "type": "Type",
                "service": "Primary service",
                "status": "Status"
            }
        ),
        use_container_width=True,
        hide_index=True
    )


# ---------------- LEADS ----------------

elif page == "Leads":

    header(
        "Leads & enquiries",
        "Capture prospective clients, track the conversation and plan the next follow-up."
    )

    with st.expander("＋ Add a new lead"):

        with st.form("leadform"):

            c1, c2 = st.columns(2)

            name = c1.text_input("Lead / business name *")
            phone = c2.text_input("Phone")
            email = c1.text_input("Email")

            service = c2.selectbox(
                "Interested service",
                ["GST Support", "ITR Preparation", "Bookkeeping",
                 "TDS", "Registration", "Other"]
            )

            source = c1.selectbox(
                "Enquiry source",
                ["Referral", "Website", "Walk-in",
                 "Social media", "Existing client", "Other"]
            )

            stage = c2.selectbox(
                "Stage",
                ["New", "Contacted", "Qualified",
                 "Proposal Sent", "Won", "Lost"]
            )

            follow = c1.date_input(
                "Next follow-up",
                value=today + timedelta(days=2)
            )

            fee = c2.number_input(
                "Estimated fee (₹)",
                min_value=0,
                step=500
            )

            notes = st.text_area("Notes")

            if st.form_submit_button("Save lead", type="primary"):

                if not name.strip():
                    st.error("Please enter a lead name.")
                else:
                    execute("""
                        INSERT INTO leads
                        (name,phone,email,service,source,
                         stage,followup,fee,notes)
                        VALUES(?,?,?,?,?,?,?,?,?)
                    """, (
                        name.strip(), phone, email, service,
                        source, stage, follow.isoformat(), fee, notes
                    ))

                    st.success("Lead saved.")
                    st.rerun()

    leads = df("SELECT * FROM leads ORDER BY id DESC")

    if len(leads):

        f = st.selectbox(
            "Filter by stage",
            ["All"] + sorted(leads.stage.dropna().unique().tolist())
        )

        shown = leads if f == "All" else leads[leads.stage == f]

        st.dataframe(
            shown[[
                "id", "name", "phone", "service",
                "source", "stage", "followup", "fee"
            ]],
            use_container_width=True,
            hide_index=True
        )

        with st.expander("Update lead stage / convert to client"):

            lid = st.selectbox(
                "Select lead",
                leads.id.tolist(),
                format_func=lambda x:
                f"{x} · {leads[leads.id==x].iloc[0]['name']}"
            )

            selected = leads[leads.id == lid].iloc[0]

            stages = [
                "New", "Contacted", "Qualified",
                "Proposal Sent", "Won", "Lost"
            ]

            newstage = st.selectbox(
                "New stage",
                stages,
                index=stages.index(selected.stage)
            )

            if st.button("Update lead"):
                execute(
                    "UPDATE leads SET stage=? WHERE id=?",
                    (newstage, int(lid))
                )
                st.rerun()

            if newstage == "Won":

                if st.button("Convert won lead into client", type="primary"):

                    exists = df(
                        "SELECT id FROM clients WHERE phone=? AND phone!=''",
                        (selected.phone,)
                    )

                    if len(exists):
                        st.warning(
                            "A client with this phone number already exists."
                        )
                    else:
                        execute("""
                            INSERT INTO clients
                            (name,type,phone,email,service,status,created)
                            VALUES(?,?,?,?,?,?,?)
                        """, (
                            selected["name"],
                            "Business" if any(
                                x in selected["name"].lower()
                                for x in ["traders", "foods", "hardware", "pvt", "llp"]
                            ) else "Individual",
                            selected.phone,
                            selected.email,
                            selected.service,
                            "Active",
                            today.isoformat()
                        ))

                        execute(
                            "UPDATE leads SET stage='Won' WHERE id=?",
                            (int(lid),)
                        )

                        st.success("Lead converted to client.")
                        st.rerun()

    else:
        st.info("No leads yet. Add your first enquiry above.")


# ---------------- CLIENTS ----------------

elif page == "Clients":

    header(
        "Client directory",
        "A single place for client details and ongoing relationships."
    )

    with st.expander("＋ Add client"):

        with st.form("clientform"):

            c1, c2 = st.columns(2)

            name = c1.text_input("Client / business name *")

            typ = c2.selectbox(
                "Client type",
                ["Individual", "Proprietor", "Partnership", "Company", "Other"]
            )

            phone = c1.text_input("Phone")
            email = c2.text_input("Email")

            service = c1.selectbox(
                "Primary service",
                ["GST Support", "ITR Preparation", "Bookkeeping",
                 "TDS", "Registration", "Other"]
            )

            status = c2.selectbox(
                "Relationship status",
                ["Active", "Onboarding", "Inactive"]
            )

            if st.form_submit_button("Create client", type="primary"):

                if not name.strip():
                    st.error("Client name is required.")
                else:
                    execute("""
                        INSERT INTO clients
                        (name,type,phone,email,service,status,created)
                        VALUES(?,?,?,?,?,?,?)
                    """, (
                        name.strip(), typ, phone, email,
                        service, status, today.isoformat()
                    ))

                    st.success("Client created.")
                    st.rerun()

    search = st.text_input(
        "Search clients",
        placeholder="Search by name, phone or email"
    )

    cdata = df("""
        SELECT * FROM clients
        WHERE status!='Archived'
    """)

    if search:
        cdata = cdata[
            cdata.apply(
                lambda r: search.lower() in
                " ".join(map(str, r.values)).lower(),
                axis=1
            )
        ]

    st.dataframe(
        cdata[[
            "id", "name", "type", "phone",
            "email", "service", "status"
        ]],
        use_container_width=True,
        hide_index=True
    )

    if len(cdata):

        with st.expander("View / update client"):

            cid = st.selectbox(
                "Choose client",
                cdata.id.tolist(),
                format_func=lambda x:
                f"CL-{x:03d} · {cdata[cdata.id==x].iloc[0]['name']}"
            )

            r = cdata[cdata.id == cid].iloc[0]

            st.write(f"**{r['name']}** · {r['type']} · {r['status']}")

            related = df("""
                SELECT service,period,due,status
                FROM assignments WHERE client_id=?
            """, (int(cid),))

            st.caption("Service assignments")

            st.dataframe(
                related,
                use_container_width=True,
                hide_index=True
            )

            if st.button("Archive client"):
                execute(
                    "UPDATE clients SET status='Archived' WHERE id=?",
                    (int(cid),)
                )
                st.success("Client archived.")
                st.rerun()


# ---------------- COMPLIANCE ----------------

elif page == "Compliance":

    header(
        "Compliance tracker",
        "Monitor service assignments and internal target dates — not statutory deadlines."
    )

    with st.expander("＋ Create assignment"):

        with st.form("assignform"):

            c1, c2 = st.columns(2)

            client = c1.selectbox("Client", list(client_options.keys()))

            service = c2.selectbox(
                "Service",
                ["GST Return", "GST Reconciliation",
                 "ITR Preparation", "TDS Return",
                 "Bookkeeping", "Registration", "Other"]
            )

            period = c1.text_input(
                "Period / financial year", "Nov 2026"
            )

            due = c2.date_input(
                "Internal due date",
                today + timedelta(days=7)
            )

            assignee = c1.text_input("Assigned to", "Staff member")

            priority = c2.selectbox(
                "Priority", ["Low", "Medium", "High"]
            )

            status = st.selectbox(
                "Status",
                ["Not Started", "Documents Requested",
                 "Documents Received", "In Progress",
                 "Pending Review", "Completed", "On Hold"]
            )

            if st.form_submit_button("Save assignment", type="primary"):

                execute("""
                    INSERT INTO assignments
                    (client_id,service,period,due,assignee,priority,status)
                    VALUES(?,?,?,?,?,?,?)
                """, (
                    client_options[client], service, period,
                    due.isoformat(), assignee, priority, status
                ))

                st.success("Assignment created.")
                st.rerun()

    data = df("""
        SELECT a.id,c.name client,a.service,a.period,
               a.due,a.assignee,a.priority,a.status
        FROM assignments a
        LEFT JOIN clients c ON c.id=a.client_id
        ORDER BY a.due
    """)

    if len(data):

        data["Attention"] = data.apply(
            lambda r: "Overdue"
            if r.due and r.due < today.isoformat()
            and r.status != "Completed"
            else "On track",
            axis=1
        )

        st.dataframe(
            data,
            use_container_width=True,
            hide_index=True
        )

        with st.expander("Update assignment status"):

            aid = st.selectbox(
                "Assignment",
                data.id.tolist(),
                format_func=lambda x:
                f"AS-{x:03d} · "
                f"{data[data.id==x].iloc[0]['client']} — "
                f"{data[data.id==x].iloc[0]['service']}"
            )

            current = data[data.id == aid].iloc[0].status

            statuses = [
                "Not Started", "Documents Requested",
                "Documents Received", "In Progress",
                "Pending Review", "Completed", "On Hold"
            ]

            new = st.selectbox(
                "Status",
                statuses,
                index=statuses.index(current)
            )

            if st.button("Save status"):
                execute(
                    "UPDATE assignments SET status=? WHERE id=?",
                    (new, int(aid))
                )
                st.rerun()

    else:
        st.info("No assignments have been created.")


# ---------------- DOCUMENTS ----------------

elif page == "Documents":

    header(
        "Document centre",
        "Track what has been requested, received and reviewed without storing sensitive files."
    )

    with st.expander("＋ Add document request"):

        with st.form("docform"):

            client = st.selectbox("Client", list(client_options.keys()))

            title = st.text_input(
                "Document name",
                placeholder="e.g. Bank statement"
            )

            status = st.selectbox(
                "Status",
                ["Requested", "Received", "Reviewed", "Accepted", "Rejected"]
            )

            due = st.date_input(
                "Requested by",
                today + timedelta(days=5)
            )

            if st.form_submit_button("Add request", type="primary"):

                if title.strip():

                    execute("""
                        INSERT INTO documents
                        (client_id,title,status,due)
                        VALUES(?,?,?,?)
                    """, (
                        client_options[client],
                        title.strip(),
                        status,
                        due.isoformat()
                    ))

                    st.success("Request added.")
                    st.rerun()

                else:
                    st.error("Enter a document name.")

    data = df("""
        SELECT d.id,c.name client,d.title,d.status,d.due
        FROM documents d
        LEFT JOIN clients c ON c.id=d.client_id
        ORDER BY d.id DESC
    """)

    if len(data):

        st.dataframe(
            data,
            use_container_width=True,
            hide_index=True
        )

        with st.expander("Update document status"):

            did = st.selectbox(
                "Document request",
                data.id.tolist(),
                format_func=lambda x:
                f"{data[data.id==x].iloc[0]['client']} · "
                f"{data[data.id==x].iloc[0]['title']}"
            )

            opts = [
                "Requested", "Received",
                "Reviewed", "Accepted", "Rejected"
            ]

            cur = data[data.id == did].iloc[0].status

            new = st.selectbox(
                "New status",
                opts,
                index=opts.index(cur)
            )

            if st.button("Update document"):
                execute(
                    "UPDATE documents SET status=? WHERE id=?",
                    (new, int(did))
                )
                st.rerun()

    else:
        st.info("No document requests yet.")


# ---------------- TASKS ----------------

elif page == "Tasks":

    header(
        "Tasks & follow-ups",
        "Give every next action an owner, priority and due date."
    )

    with st.expander("＋ Create task"):

        with st.form("taskform"):

            title = st.text_input("Task title *")

            c1, c2 = st.columns(2)

            client = c1.selectbox(
                "Related client",
                ["— None —"] + list(client_options.keys())
            )

            assignee = c2.text_input("Assigned to", "Staff member")

            priority = c1.selectbox(
                "Priority", ["Low", "Medium", "High"]
            )

            due = c2.date_input(
                "Due date",
                today + timedelta(days=2)
            )

            status = st.selectbox(
                "Status", ["Open", "In Progress", "Completed"]
            )

            if st.form_submit_button("Create task", type="primary"):

                if title.strip():

                    cid = client_options.get(client)

                    execute("""
                        INSERT INTO tasks
                        (title,client_id,assignee,priority,due,status)
                        VALUES(?,?,?,?,?,?)
                    """, (
                        title.strip(), cid, assignee,
                        priority, due.isoformat(), status
                    ))

                    st.success("Task created.")
                    st.rerun()

                else:
                    st.error("Task title is required.")

    data = df("""
        SELECT t.id,t.title,c.name client,t.assignee,
               t.priority,t.due,t.status
        FROM tasks t
        LEFT JOIN clients c ON c.id=t.client_id
        ORDER BY t.due
    """)

    if len(data):

        st.dataframe(
            data,
            use_container_width=True,
            hide_index=True
        )

        with st.expander("Update task"):

            tid = st.selectbox(
                "Task",
                data.id.tolist(),
                format_func=lambda x:
                f"{data[data.id==x].iloc[0]['title']} · "
                f"{data[data.id==x].iloc[0]['status']}"
            )

            opts = ["Open", "In Progress", "Completed"]

            cur = data[data.id == tid].iloc[0].status

            new = st.selectbox(
                "Status",
                opts,
                index=opts.index(cur)
            )

            if st.button("Save task"):
                execute(
                    "UPDATE tasks SET status=? WHERE id=?",
                    (new, int(tid))
                )
                st.rerun()

    else:
        st.info("No tasks yet.")


# ---------------- BILLING ----------------

elif page == "Billing":

    header(
        "Invoices & payments",
        "Record fees and receipts, and keep outstanding balances visible."
    )

    with st.expander("＋ Create invoice"):

        with st.form("invoiceform"):

            number = st.text_input(
                "Invoice number",
                f"TF-{today.year}-"
                f"{(int(df('SELECT COUNT(*) n FROM invoices').iloc[0,0])+1):03d}"
            )

            client = st.selectbox(
                "Client", list(client_options.keys())
            )

            desc = st.text_input("Service description")

            c1, c2 = st.columns(2)

            issue = c1.date_input("Issue date", today)

            due = c2.date_input(
                "Payment due date",
                today + timedelta(days=15)
            )

            total = st.number_input(
                "Invoice total (₹)",
                min_value=0.0,
                step=500.0
            )

            if st.form_submit_button("Save invoice", type="primary"):

                try:

                    execute("""
                        INSERT INTO invoices
                        (number,client_id,description,issue,due,total)
                        VALUES(?,?,?,?,?,?)
                    """, (
                        number,
                        client_options[client],
                        desc,
                        issue.isoformat(),
                        due.isoformat(),
                        total
                    ))

                    st.success("Invoice created.")
                    st.rerun()

                except sqlite3.IntegrityError:
                    st.error("Invoice number already exists.")

    invoices = df("""
        SELECT i.id,i.number,c.name client,i.description,
               i.issue,i.due,i.total,
               COALESCE(p.paid,0) paid,
               (i.total-COALESCE(p.paid,0)) balance
        FROM invoices i
        LEFT JOIN clients c ON c.id=i.client_id
        LEFT JOIN (
            SELECT invoice_id,SUM(amount) paid
            FROM payments GROUP BY invoice_id
        ) p ON p.invoice_id=i.id
        ORDER BY i.id DESC
    """)

    if len(invoices):

        show = invoices.copy()

        show["Status"] = show.apply(
            lambda r: "Paid"
            if r.balance <= 0
            else "Part-paid"
            if r.paid > 0
            else "Unpaid",
            axis=1
        )

        st.dataframe(
            show[[
                "number", "client", "description",
                "issue", "due", "total", "paid",
                "balance", "Status"
            ]],
            use_container_width=True,
            hide_index=True
        )

        with st.expander("＋ Record payment"):

            inv_id = st.selectbox(
                "Invoice",
                invoices.id.tolist(),
                format_func=lambda x:
                f"{invoices[invoices.id==x].iloc[0]['number']} · "
                f"Balance {money(invoices[invoices.id==x].iloc[0]['balance'])}"
            )

            amount = st.number_input(
                "Payment amount (₹)",
                min_value=0.01,
                step=100.0
            )

            paid_on = st.date_input("Payment date", today)

            balance = float(
                invoices[invoices.id == inv_id].iloc[0].balance
            )

            if st.button("Record payment", type="primary"):

                if amount > balance:
                    st.error(
                        "Payment cannot exceed the outstanding balance."
                    )

                else:
                    execute("""
                        INSERT INTO payments
                        (invoice_id,amount,paid_on)
                        VALUES(?,?,?)
                    """, (
                        int(inv_id),
                        amount,
                        paid_on.isoformat()
                    ))

                    st.success("Payment recorded.")
                    st.rerun()

    else:
        st.info("No invoices yet.")


# ---------------- REPORTS ----------------

elif page == "Reports":

    header(
        "Reports & analytics",
        "A practical overview of clients, workload and receivables."
    )

    c1, c2, c3 = st.columns(3)

    c1.metric("Total clients", len(clients))

    ass = df("""
        SELECT status,COUNT(*) count
        FROM assignments GROUP BY status
    """)

    c2.metric(
        "Assignments",
        int(ass["count"].sum()) if len(ass) else 0
    )

    inv = df("""
        SELECT
            COALESCE(SUM(i.total),0) billed,
            COALESCE(SUM(p.paid),0) collected
        FROM invoices i
        LEFT JOIN (
            SELECT invoice_id,SUM(amount) paid
            FROM payments GROUP BY invoice_id
        ) p ON p.invoice_id=i.id
    """)

    c3.metric(
        "Collected",
        money(inv.iloc[0].collected)
    )

    left, right = st.columns(2)

    with left:

        st.markdown("**Client service mix**")

        mix = df("""
            SELECT service,COUNT(*) count
            FROM clients
            WHERE status!='Archived'
            GROUP BY service
        """)

        if len(mix):
            st.plotly_chart(
                px.bar(
                    mix,
                    x="service",
                    y="count",
                    color="service"
                ),
                use_container_width=True
            )

    with right:

        st.markdown("**Assignment status**")

        if len(ass):
            st.plotly_chart(
                px.pie(
                    ass,
                    names="status",
                    values="count",
                    hole=.45
                ),
                use_container_width=True
            )

    st.markdown("**Receivables register**")

    receivables = df("""
        SELECT i.number,c.name client,i.total,
               COALESCE(p.paid,0) paid,
               i.total-COALESCE(p.paid,0) balance
        FROM invoices i
        JOIN clients c ON c.id=i.client_id
        LEFT JOIN (
            SELECT invoice_id,SUM(amount) paid
            FROM payments GROUP BY invoice_id
        ) p ON p.invoice_id=i.id
    """)

    st.dataframe(
        receivables,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "⬇ Download receivables CSV",
        receivables.to_csv(index=False).encode("utf-8"),
        "taxflow_receivables.csv",
        "text/csv"
    )

    st.markdown("**Export client register**")

    st.download_button(
        "⬇ Download clients CSV",
        clients.to_csv(index=False).encode("utf-8"),
        "taxflow_clients.csv",
        "text/csv"
    )


# ---------------- FOOTER ----------------

st.markdown("---")

st.markdown(
    '<div class="small-muted">'
    'TaxFlow CRM · Academic demonstration prototype · '
    'Fictional sample records · Internal dates are not statutory deadlines.'
    '</div>',
    unsafe_allow_html=True
)
