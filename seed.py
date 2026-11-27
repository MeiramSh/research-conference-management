# Requirement 1.4, 1.12, 1.13, 1.14, 1.15, 2.0, 2.0a, 2.1, 2.2 — Repeatable PostgreSQL schema initialization, deterministic sample dataset seeding, reset, and 15-table row-count display.
import argparse
from datetime import date, datetime

from sqlalchemy import text

from app.database import SessionLocal, init_db
from app.models import (
    AppUser,
    Author,
    AuthorResearchArea,
    Conference,
    ConferenceHost,
    ConferenceReviewer,
    ConferenceSession,
    Paper,
    PaperAuthor,
    PaperKeyword,
    PaperVersion,
    Review,
    Reviewer,
    ReviewerExpertise,
    Track,
)

ALL_TABLES = [
    "app_user",
    "author",
    "author_research_area",
    "reviewer",
    "reviewer_expertise",
    "conference",
    "conference_host",
    "conference_reviewer",
    "track",
    "conference_session",
    "paper",
    "paper_keyword",
    "paper_author",
    "paper_version",
    "review",
]


# Requirement 1.4, 2.0a — Clear all 15 tables with RESTART IDENTITY CASCADE for repeatable resets.
def _truncate_all(db) -> None:
    tables_csv = ", ".join(ALL_TABLES)
    db.execute(text(f"TRUNCATE TABLE {tables_csv} RESTART IDENTITY CASCADE"))


# Requirement 1.12, 1.13, 1.14, 1.15, 2.2 — Insert deterministic sample dataset satisfying all record counts, roles, named users, cities, statuses, and domain invariants.
def _insert_sample_data(db) -> None:
    # 1. Users (12 users)
    users_spec = [
        ("Arman", "Armanov", "arman.armanov@example.com", "Nazarbayev University", "Kazakhstan", "+77010000001"),
        ("Amina", "Aminova", "amina.aminova@example.com", "Astana IT University", "Kazakhstan", "+77010000002"),
        ("Dana", "Serikova", "dana.serikova@example.com", "KBTU", "Kazakhstan", "+77010000003"),
        ("Timur", "Kassymov", "timur.kassymov@example.com", "Al-Farabi KazNU", "Kazakhstan", "+77010000004"),
        ("Alina", "Nurpeisova", "alina.nurpeisova@example.com", "Satbayev University", "Kazakhstan", "+77010000005"),
        ("Nurlan", "Bekov", "nurlan.bekov@example.com", "Nazarbayev University", "Kazakhstan", "+77010000006"),
        ("Saule", "Tolegenova", "saule.tolegenova@example.com", "ENU", "Kazakhstan", "+77010000007"),
        ("Yerlan", "Suleimenov", "yerlan.suleimenov@example.com", "KBTU", "Kazakhstan", "+77010000008"),
        ("Madina", "Omarova", "madina.omarova@example.com", "Astana IT University", "Kazakhstan", "+77010000009"),
        ("Ruslan", "Akhmetov", "ruslan.akhmetov@example.com", "SDU", "Kazakhstan", "+77010000010"),
        ("Kamila", "Zhaksylykova", "kamila.zhaksylykova@example.com", "Al-Farabi KazNU", "Kazakhstan", "+77010000011"),
        ("Dias", "Mukanov", "dias.mukanov@example.com", "Auezov University", "Kazakhstan", "+77010000012"),
    ]
    users: dict[str, AppUser] = {}
    for given_name, surname, email, affiliation, country, phone_number in users_spec:
        u = AppUser(
            given_name=given_name,
            surname=surname,
            email=email,
            affiliation=affiliation,
            country=country,
            phone_number=phone_number,
        )
        db.add(u)
        users[email] = u
    db.flush()

    # 2. Authors (7: 2 both-role + 5 author-only)
    authors_spec = [
        ("arman.armanov@example.com", "0000-0001-0001-0001", ["Machine Learning", "Distributed Systems"]),
        ("amina.aminova@example.com", "0000-0001-0001-0002", ["Computer Vision", "Cryptography"]),
        ("dana.serikova@example.com", None, ["Reinforcement Learning", "Consensus Protocols"]),
        ("timur.kassymov@example.com", "0000-0001-0001-0004", ["Databases", "Security"]),
        ("alina.nurpeisova@example.com", "0000-0001-0001-0005", ["Stream Processing", "Cybersecurity"]),
        ("ruslan.akhmetov@example.com", "0000-0001-0001-0010", ["Query Optimization", "Storage Systems"]),
        ("kamila.zhaksylykova@example.com", None, ["Graph Learning", "Distributed Algorithms"]),
    ]
    for email, orcid, areas in authors_spec:
        uid = users[email].user_id
        db.add(Author(author_id=uid, orcid=orcid))
        for area in areas:
            db.add(AuthorResearchArea(author_id=uid, area_label=area))
    db.flush()

    # 3. Reviewers (7: 2 both-role + 5 reviewer-only)
    reviewers_spec = [
        ("arman.armanov@example.com", 8, ["Distributed Systems", "Machine Learning"]),
        ("alina.nurpeisova@example.com", 5, ["Cybersecurity", "Stream Processing"]),
        ("nurlan.bekov@example.com", 12, ["Artificial Intelligence", "Database Systems"]),
        ("saule.tolegenova@example.com", 9, ["Data Engineering", "Machine Learning"]),
        ("yerlan.suleimenov@example.com", 6, ["Computer Vision", "Quantum Computing"]),
        ("madina.omarova@example.com", 3, ["Cloud Computing", "HCI"]),
        ("dias.mukanov@example.com", 0, ["Applied Mathematics", "Optimization"]),
    ]
    for email, years_exp, expertise_list in reviewers_spec:
        uid = users[email].user_id
        db.add(Reviewer(reviewer_id=uid, years_experience=years_exp))
        for area in expertise_list:
            db.add(ReviewerExpertise(reviewer_id=uid, area_label=area))
    db.flush()

    # 4. Conferences (3: Astana, Almaty, and Shymkent empty conference)
    conf_astana = Conference(
        name="Astana International Computing Conference",
        acronym="AICC2026",
        description="Flagship computing research conference in Astana.",
        city="Astana",
        country="Kazakhstan",
        start_date=date(2026, 9, 15),
        end_date=date(2026, 9, 17),
        submission_deadline=date(2026, 6, 1),
        review_deadline=date(2026, 7, 15),
    )
    conf_almaty = Conference(
        name="Almaty Distributed Systems Symposium",
        acronym="ADSS2026",
        description="Symposium on distributed computing and security in Almaty.",
        city="Almaty",
        country="Kazakhstan",
        start_date=date(2026, 10, 20),
        end_date=date(2026, 10, 22),
        submission_deadline=date(2026, 7, 1),
        review_deadline=date(2026, 8, 15),
    )
    conf_shymkent = Conference(
        name="Shymkent Applied Math Forum",
        acronym="SAMF2026",
        description="Annual forum on applied mathematics and optimization.",
        city="Shymkent",
        country="Kazakhstan",
        start_date=date(2026, 11, 10),
        end_date=date(2026, 11, 11),
        submission_deadline=date(2026, 8, 1),
        review_deadline=date(2026, 9, 15),
    )
    db.add_all([conf_astana, conf_almaty, conf_shymkent])
    db.flush()

    # 5. Conference hosts
    db.add_all(
        [
            ConferenceHost(conference_id=conf_astana.conference_id, host_name="Nazarbayev University"),
            ConferenceHost(conference_id=conf_astana.conference_id, host_name="Astana IT University"),
            ConferenceHost(conference_id=conf_almaty.conference_id, host_name="KBTU"),
            ConferenceHost(conference_id=conf_almaty.conference_id, host_name="Al-Farabi KazNU"),
            ConferenceHost(conference_id=conf_shymkent.conference_id, host_name="Auezov University"),
        ]
    )

    # 6. Conference reviewer pools
    astana_reviewers = [
        "arman.armanov@example.com",
        "alina.nurpeisova@example.com",
        "nurlan.bekov@example.com",
        "saule.tolegenova@example.com",
        "yerlan.suleimenov@example.com",
        "madina.omarova@example.com",
    ]
    almaty_reviewers = [
        "arman.armanov@example.com",
        "alina.nurpeisova@example.com",
        "nurlan.bekov@example.com",
        "saule.tolegenova@example.com",
        "yerlan.suleimenov@example.com",
        "dias.mukanov@example.com",
    ]
    shymkent_reviewers = [
        "yerlan.suleimenov@example.com",
        "dias.mukanov@example.com",
    ]
    for email in astana_reviewers:
        db.add(ConferenceReviewer(conference_id=conf_astana.conference_id, reviewer_id=users[email].user_id))
    for email in almaty_reviewers:
        db.add(ConferenceReviewer(conference_id=conf_almaty.conference_id, reviewer_id=users[email].user_id))
    for email in shymkent_reviewers:
        db.add(ConferenceReviewer(conference_id=conf_shymkent.conference_id, reviewer_id=users[email].user_id))
    db.flush()

    # 7. Tracks (including empty track in Astana and empty track in Shymkent)
    track_ai = Track(
        conference_id=conf_astana.conference_id,
        name="AI & Machine Learning",
        description="Machine learning theory and applications.",
        research_area="Artificial Intelligence",
        coordinator_id=users["nurlan.bekov@example.com"].user_id,
    )
    track_data = Track(
        conference_id=conf_astana.conference_id,
        name="Data Systems",
        description="Databases, indexing, and stream processing.",
        research_area="Database Systems",
        coordinator_id=users["saule.tolegenova@example.com"].user_id,
    )
    track_quantum_empty = Track(
        conference_id=conf_astana.conference_id,
        name="Quantum Computing",
        description="Emerging quantum algorithms and hardware.",
        research_area="Quantum Computing",
        coordinator_id=users["yerlan.suleimenov@example.com"].user_id,
    )
    track_dist = Track(
        conference_id=conf_almaty.conference_id,
        name="Distributed Computing",
        description="Fault-tolerant distributed algorithms and storage.",
        research_area="Distributed Systems",
        coordinator_id=users["arman.armanov@example.com"].user_id,
    )
    track_sec = Track(
        conference_id=conf_almaty.conference_id,
        name="Cybersecurity",
        description="Applied cryptography and network security.",
        research_area="Cybersecurity",
        coordinator_id=users["alina.nurpeisova@example.com"].user_id,
    )
    track_math_empty = Track(
        conference_id=conf_shymkent.conference_id,
        name="Applied Mathematics",
        description="Numerical analysis and optimization.",
        research_area="Applied Mathematics",
        coordinator_id=users["dias.mukanov@example.com"].user_id,
    )
    db.add_all([track_ai, track_data, track_quantum_empty, track_dist, track_sec, track_math_empty])
    db.flush()

    # 8. Conference sessions (including empty session in Astana)
    sess_astana_1 = ConferenceSession(
        conference_id=conf_astana.conference_id,
        title="AI Oral Session",
        session_date=date(2026, 9, 15),
        start_time=datetime.strptime("09:00", "%H:%M").time(),
        end_time=datetime.strptime("11:00", "%H:%M").time(),
        room_label="Room A101",
        chair_id=users["nurlan.bekov@example.com"].user_id,
    )
    sess_astana_2 = ConferenceSession(
        conference_id=conf_astana.conference_id,
        title="Data Systems Oral Session",
        session_date=date(2026, 9, 16),
        start_time=datetime.strptime("14:00", "%H:%M").time(),
        end_time=datetime.strptime("16:00", "%H:%M").time(),
        room_label="Room B202",
        chair_id=users["saule.tolegenova@example.com"].user_id,
    )
    sess_astana_empty = ConferenceSession(
        conference_id=conf_astana.conference_id,
        title="Future Trends Panel",
        session_date=date(2026, 9, 17),
        start_time=datetime.strptime("10:00", "%H:%M").time(),
        end_time=datetime.strptime("12:00", "%H:%M").time(),
        room_label="Room C303",
        chair_id=users["madina.omarova@example.com"].user_id,
    )
    sess_almaty_1 = ConferenceSession(
        conference_id=conf_almaty.conference_id,
        title="Distributed Systems Oral Session",
        session_date=date(2026, 10, 20),
        start_time=datetime.strptime("10:00", "%H:%M").time(),
        end_time=datetime.strptime("12:00", "%H:%M").time(),
        room_label="Hall 1",
        chair_id=users["arman.armanov@example.com"].user_id,
    )
    db.add_all([sess_astana_1, sess_astana_2, sess_astana_empty, sess_almaty_1])
    db.flush()

    # 9. Papers (12 papers covering all 5 statuses, scheduled/unscheduled accepted, withdrawn by Amina)
    papers_spec = [
        # p1: accepted + scheduled (Astana), multi-author, multi-version
        (
            track_ai.track_id,
            "Sparse Transformers for Low-Resource Languages",
            "Efficient sparse attention architectures for Turkic languages.",
            date(2026, 5, 10),
            "accepted",
            sess_astana_1.session_id,
            [("arman.armanov@example.com", 1, True), ("dana.serikova@example.com", 2, False)],
            ["transformers", "nlp"],
            [
                (1, "/files/p1_v1.pdf", datetime(2026, 5, 10, 10, 0, 0), "Initial submission"),
                (2, "/files/p1_v2.pdf", datetime(2026, 7, 25, 14, 30, 0), "Camera-ready revision"),
            ],
        ),
        # p2: accepted + scheduled (Astana), multi-author, multi-version
        (
            track_ai.track_id,
            "Federated Medical Imaging at Scale",
            "Privacy-preserving federated training for radiology models.",
            date(2026, 5, 12),
            "accepted",
            sess_astana_1.session_id,
            [("amina.aminova@example.com", 1, True), ("timur.kassymov@example.com", 2, False)],
            ["computer vision", "federated learning"],
            [
                (1, "/files/p2_v1.pdf", datetime(2026, 5, 12, 9, 15, 0), None),
                (2, "/files/p2_v2.pdf", datetime(2026, 7, 26, 11, 0, 0), "Addressed reviewer comments"),
            ],
        ),
        # p3: accepted + unscheduled (session_id IS NULL)
        (
            track_ai.track_id,
            "Offline Reinforcement Learning under Distribution Shift",
            "Conservative value estimation for safety-critical control.",
            date(2026, 5, 14),
            "accepted",
            None,
            [("dana.serikova@example.com", 1, True)],
            ["reinforcement learning"],
            [
                (1, "/files/p3_v1.pdf", datetime(2026, 5, 14, 16, 45, 0), "Initial submission"),
            ],
        ),
        # p4: accepted + scheduled (Astana), multi-author, multi-version
        (
            track_data.track_id,
            "Adaptive Learned Indexes for PostgreSQL",
            "Integrating lightweight learned index structures into relational storage.",
            date(2026, 5, 15),
            "accepted",
            sess_astana_2.session_id,
            [("timur.kassymov@example.com", 1, True), ("ruslan.akhmetov@example.com", 2, False)],
            ["postgresql", "indexing"],
            [
                (1, "/files/p4_v1.pdf", datetime(2026, 5, 15, 12, 0, 0), "Initial draft"),
                (2, "/files/p4_v2.pdf", datetime(2026, 7, 28, 15, 10, 0), "Added TPC-H benchmarks"),
            ],
        ),
        # p5: under review
        (
            track_data.track_id,
            "Deterministic Checkpointing in Streaming Engines",
            "Low-latency barrier alignment for stateful stream operators.",
            date(2026, 5, 18),
            "under review",
            None,
            [("alina.nurpeisova@example.com", 1, True)],
            ["stream processing"],
            [
                (1, "/files/p5_v1.pdf", datetime(2026, 5, 18, 8, 30, 0), None),
            ],
        ),
        # p6: submitted, multi-author
        (
            track_data.track_id,
            "Cost-Based Join Ordering with Cardinality Bounds",
            "Upper-bound cardinality estimators for robust query plans.",
            date(2026, 5, 20),
            "submitted",
            None,
            [("ruslan.akhmetov@example.com", 1, True), ("kamila.zhaksylykova@example.com", 2, False)],
            ["query optimization"],
            [
                (1, "/files/p6_v1.pdf", datetime(2026, 5, 20, 17, 0, 0), "Initial submission"),
            ],
        ),
        # p7: rejected
        (
            track_ai.track_id,
            "Heuristic Pruning for Static Graph Neural Networks",
            "Empirical evaluation of magnitude pruning on citation graphs.",
            date(2026, 5, 22),
            "rejected",
            None,
            [("kamila.zhaksylykova@example.com", 1, True)],
            ["graph neural networks"],
            [
                (1, "/files/p7_v1.pdf", datetime(2026, 5, 22, 13, 20, 0), None),
            ],
        ),
        # p8: withdrawn, Amina is corresponding author!
        (
            track_data.track_id,
            "Unified Lakehouse Compaction Policies",
            "Preliminary study on compaction schedules in open table formats.",
            date(2026, 5, 24),
            "withdrawn",
            None,
            [("amina.aminova@example.com", 1, True), ("arman.armanov@example.com", 2, False)],
            ["data lakes", "storage"],
            [
                (1, "/files/p8_v1.pdf", datetime(2026, 5, 24, 11, 5, 0), "Withdrawn by authors"),
            ],
        ),
        # p9: accepted + scheduled (Almaty), multi-author, multi-version
        (
            track_dist.track_id,
            "Geo-Distributed Consensus with Pipelined Leases",
            "Reducing tail commit latency across continental WAN links.",
            date(2026, 6, 10),
            "accepted",
            sess_almaty_1.session_id,
            [("dana.serikova@example.com", 1, True), ("kamila.zhaksylykova@example.com", 2, False)],
            ["consensus", "raft"],
            [
                (1, "/files/p9_v1.pdf", datetime(2026, 6, 10, 10, 0, 0), "Initial submission"),
                (2, "/files/p9_v2.pdf", datetime(2026, 8, 25, 16, 0, 0), "Final camera-ready"),
            ],
        ),
        # p10: accepted + unscheduled (Almaty)
        (
            track_dist.track_id,
            "Erasure-Coded Object Stores with Fast Recovery",
            "Locality-aware repair codes for regional cloud clusters.",
            date(2026, 6, 12),
            "accepted",
            None,
            [("ruslan.akhmetov@example.com", 1, True)],
            ["distributed storage"],
            [
                (1, "/files/p10_v1.pdf", datetime(2026, 6, 12, 14, 15, 0), None),
            ],
        ),
        # p11: under review (Almaty)
        (
            track_sec.track_id,
            "Formal Verification of Zero-Trust Service Meshes",
            "Automated policy equivalence checking for mTLS topologies.",
            date(2026, 6, 15),
            "under review",
            None,
            [("timur.kassymov@example.com", 1, True)],
            ["zero trust", "verification"],
            [
                (1, "/files/p11_v1.pdf", datetime(2026, 6, 15, 9, 45, 0), "Initial submission"),
            ],
        ),
        # p12: submitted (Almaty)
        (
            track_sec.track_id,
            "Post-Quantum Key Exchange on Constrained IoT Devices",
            "Benchmarking lattice-based KEMs on ARM Cortex-M microcontrollers.",
            date(2026, 6, 20),
            "submitted",
            None,
            [("amina.aminova@example.com", 1, True)],
            ["cryptography", "iot"],
            [
                (1, "/files/p12_v1.pdf", datetime(2026, 6, 20, 18, 0, 0), None),
            ],
        ),
    ]

    papers: list[Paper] = []
    for (
        track_id,
        title,
        abstract,
        sub_date,
        status,
        session_id,
        author_links,
        keywords,
        versions,
    ) in papers_spec:
        paper = Paper(
            track_id=track_id,
            title=title,
            abstract=abstract,
            submission_date=sub_date,
            status=status,
            session_id=session_id,
        )
        db.add(paper)
        db.flush()
        papers.append(paper)

        for email, pos, is_corr in author_links:
            db.add(
                PaperAuthor(
                    paper_id=paper.paper_id,
                    author_id=users[email].user_id,
                    author_position=pos,
                    is_corresponding=is_corr,
                )
            )
        for kw in keywords:
            db.add(PaperKeyword(paper_id=paper.paper_id, keyword=kw))
        for version_no, file_loc, uploaded_at, note in versions:
            db.add(
                PaperVersion(
                    paper_id=paper.paper_id,
                    version_no=version_no,
                    file_location=file_loc,
                    uploaded_at=uploaded_at,
                    change_note=note,
                )
            )
    db.flush()

    # 10. Reviews (12 reviews, zero self-reviews, varied reviewer counts: [4, 3, 2, 2, 1], plus 0-review reviewers Madina & Dias)
    reviews_spec = [
        # Nurlan (#6): 4 reviews (papers 1, 2, 3, 4)
        (0, "nurlan.bekov@example.com", 5, "accept", "Strong experimental methodology and clear writing.", "Top paper candidate.", date(2026, 7, 1)),
        (1, "nurlan.bekov@example.com", 4, "accept", "Solid privacy analysis and meaningful benchmarks.", None, date(2026, 7, 2)),
        (2, "nurlan.bekov@example.com", 4, "accept", "Well-motivated theoretical bounds.", "Minor notation cleanup needed.", date(2026, 7, 3)),
        (3, "nurlan.bekov@example.com", 5, "accept", "Impressive integration into PostgreSQL internals.", None, date(2026, 7, 4)),
        # Saule (#7): 3 reviews (papers 1, 4, 5)
        (0, "saule.tolegenova@example.com", 4, "accept", "Compelling speedups on real datasets.", None, date(2026, 7, 5)),
        (3, "saule.tolegenova@example.com", 4, "accept", "Good evaluation; clarify memory overhead.", "Solid systems work.", date(2026, 7, 6)),
        (4, "saule.tolegenova@example.com", 3, "accept", "Promising checkpointing design; needs failure recovery plots.", None, date(2026, 7, 7)),
        # Yerlan (#8): 2 reviews (papers 2, 7)
        (1, "yerlan.suleimenov@example.com", 4, "accept", "Well-structured federated learning pipeline.", None, date(2026, 7, 8)),
        (6, "yerlan.suleimenov@example.com", 2, "reject", "Insufficient novelty compared to prior pruning baselines.", "Weak empirical justification.", date(2026, 7, 9)),
        # Arman (#1): 2 reviews (papers 9, 10 — not authored by Arman)
        (8, "arman.armanov@example.com", 5, "accept", "Excellent WAN latency reductions and clean proof.", "Strong accept.", date(2026, 8, 1)),
        (9, "arman.armanov@example.com", 4, "accept", "Practical erasure-coding recovery improvement.", None, date(2026, 8, 2)),
        # Alina (#5): 1 review (paper 11 — not authored by Alina)
        (10, "alina.nurpeisova@example.com", 3, "accept", "Good formal model; expand scalability evaluation.", None, date(2026, 8, 5)),
    ]
    for paper_idx, reviewer_email, score, rec, comments, conf_comments, sub_date in reviews_spec:
        db.add(
            Review(
                paper_id=papers[paper_idx].paper_id,
                reviewer_id=users[reviewer_email].user_id,
                overall_score=score,
                recommendation=rec,
                comments_for_authors=comments,
                confidential_comments=conf_comments,
                review_submission_date=sub_date,
            )
        )


# Requirement 2.2 — Display the row count of all 15 tables after population.
def _print_table_counts(db) -> None:
    for table in sorted(ALL_TABLES):
        count = db.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar_one()
        print(f"TABLE {table}: {count}")


# Requirement 1.4, 2.0a, 2.1, 2.2 — Initialize tables/constraints/view, idempotently seed or reset data, and print all table counts.
def seed_database(reset: bool = False) -> None:
    init_db()
    with SessionLocal() as db:
        if reset:
            _truncate_all(db)
            _insert_sample_data(db)
            db.commit()
        else:
            existing_users = db.execute(text("SELECT COUNT(*) FROM app_user")).scalar_one()
            if existing_users == 0:
                _insert_sample_data(db)
                db.commit()
        _print_table_counts(db)


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the conference management database.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Truncate all tables and re-insert the initial sample dataset.",
    )
    args = parser.parse_args()
    seed_database(reset=args.reset)


if __name__ == "__main__":
    main()
