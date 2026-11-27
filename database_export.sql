-- =============================================================================
-- Research Conference Management Service (Prototype) — PostgreSQL Database Export
-- =============================================================================
-- Contents:
--   - Complete DDL for all 15 normalized tables:
--       app_user, author, author_research_area, reviewer, reviewer_expertise,
--       conference, conference_host, conference_reviewer, track,
--       conference_session, paper, paper_keyword, paper_author,
--       paper_version, review
--   - All Primary Keys, 19 Foreign Keys (11 ON DELETE CASCADE,
--     7 ON DELETE RESTRICT, 1 ON DELETE SET NULL), 3 UNIQUE constraints,
--     and 8 CHECK constraints.
--   - PostgreSQL view: accepted_paper_schedule (14 columns).
--   - Complete deterministic initial sample dataset.
--
-- Triggers Note:
--   No database triggers are implemented in this schema. All integrity rules
--   are enforced via declarative SQL constraints (PK, FK, UNIQUE, CHECK,
--   NOT NULL) and application-level transactional validation.
--
-- Restoration Command:
--   createdb conference_db && psql -v ON_ERROR_STOP=1 -d conference_db -f database_export.sql
-- =============================================================================

--
-- PostgreSQL database dump
--

\restrict uf4RFR70PXfGzQUvdx5Ackjbc6Hiyyj6ZYM3dzUpzNe9OJTSQq6ydqag9IxKhKO

-- Dumped from database version 17.11 (Debian 17.11-0+deb13u1)
-- Dumped by pg_dump version 17.11 (Debian 17.11-0+deb13u1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: app_user; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.app_user (
    user_id integer NOT NULL,
    given_name text NOT NULL,
    surname text NOT NULL,
    email text NOT NULL,
    affiliation text NOT NULL,
    country text NOT NULL,
    phone_number text NOT NULL
);


--
-- Name: conference; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.conference (
    conference_id integer NOT NULL,
    name text NOT NULL,
    acronym text NOT NULL,
    description text NOT NULL,
    city text NOT NULL,
    country text NOT NULL,
    start_date date NOT NULL,
    end_date date NOT NULL,
    submission_deadline date NOT NULL,
    review_deadline date NOT NULL,
    CONSTRAINT ck_conference_end_date_gte_start_date CHECK ((end_date >= start_date))
);


--
-- Name: conference_session; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.conference_session (
    session_id integer NOT NULL,
    conference_id integer NOT NULL,
    title text NOT NULL,
    session_date date NOT NULL,
    start_time time without time zone NOT NULL,
    end_time time without time zone NOT NULL,
    room_label text NOT NULL,
    chair_id integer NOT NULL,
    CONSTRAINT ck_conference_session_end_time_gt_start_time CHECK ((end_time > start_time))
);


--
-- Name: paper; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.paper (
    paper_id integer NOT NULL,
    track_id integer NOT NULL,
    title text NOT NULL,
    abstract text NOT NULL,
    submission_date date NOT NULL,
    status text NOT NULL,
    session_id integer,
    CONSTRAINT ck_paper_status_valid CHECK ((status = ANY (ARRAY['submitted'::text, 'under review'::text, 'accepted'::text, 'rejected'::text, 'withdrawn'::text])))
);


--
-- Name: paper_author; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.paper_author (
    paper_id integer NOT NULL,
    author_id integer NOT NULL,
    author_position integer NOT NULL,
    is_corresponding boolean NOT NULL,
    CONSTRAINT ck_paper_author_position_positive CHECK ((author_position > 0))
);


--
-- Name: track; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.track (
    track_id integer NOT NULL,
    conference_id integer NOT NULL,
    name text NOT NULL,
    description text NOT NULL,
    research_area text NOT NULL,
    coordinator_id integer NOT NULL
);


--
-- Name: accepted_paper_schedule; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.accepted_paper_schedule AS
 SELECT p.paper_id,
    p.title AS paper_title,
    c.conference_id,
    c.acronym AS conference_acronym,
    t.name AS track_name,
    s.session_id,
    s.title AS session_title,
    s.session_date,
    s.start_time,
    s.end_time,
    s.room_label,
    ((chair_u.given_name || ' '::text) || chair_u.surname) AS chair_full_name,
    ((corr_u.given_name || ' '::text) || corr_u.surname) AS corresponding_author_full_name,
    corr_u.email AS corresponding_author_email
   FROM ((((((public.paper p
     JOIN public.track t ON ((p.track_id = t.track_id)))
     JOIN public.conference c ON ((t.conference_id = c.conference_id)))
     JOIN public.conference_session s ON ((p.session_id = s.session_id)))
     JOIN public.app_user chair_u ON ((s.chair_id = chair_u.user_id)))
     JOIN public.paper_author pa ON (((pa.paper_id = p.paper_id) AND (pa.is_corresponding = true))))
     JOIN public.app_user corr_u ON ((pa.author_id = corr_u.user_id)))
  WHERE ((p.session_id IS NOT NULL) AND (p.status = 'accepted'::text));


--
-- Name: app_user_user_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.app_user_user_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: app_user_user_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.app_user_user_id_seq OWNED BY public.app_user.user_id;


--
-- Name: author; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.author (
    author_id integer NOT NULL,
    orcid text
);


--
-- Name: author_research_area; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.author_research_area (
    author_id integer NOT NULL,
    area_label text NOT NULL
);


--
-- Name: conference_conference_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.conference_conference_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: conference_conference_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.conference_conference_id_seq OWNED BY public.conference.conference_id;


--
-- Name: conference_host; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.conference_host (
    conference_id integer NOT NULL,
    host_name text NOT NULL
);


--
-- Name: conference_reviewer; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.conference_reviewer (
    conference_id integer NOT NULL,
    reviewer_id integer NOT NULL
);


--
-- Name: conference_session_session_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.conference_session_session_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: conference_session_session_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.conference_session_session_id_seq OWNED BY public.conference_session.session_id;


--
-- Name: paper_keyword; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.paper_keyword (
    paper_id integer NOT NULL,
    keyword text NOT NULL
);


--
-- Name: paper_paper_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.paper_paper_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: paper_paper_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.paper_paper_id_seq OWNED BY public.paper.paper_id;


--
-- Name: paper_version; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.paper_version (
    paper_id integer NOT NULL,
    version_no integer NOT NULL,
    file_location text NOT NULL,
    uploaded_at timestamp without time zone NOT NULL,
    change_note text,
    CONSTRAINT ck_paper_version_no_positive CHECK ((version_no > 0))
);


--
-- Name: review; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.review (
    review_id integer NOT NULL,
    paper_id integer NOT NULL,
    reviewer_id integer NOT NULL,
    overall_score integer NOT NULL,
    recommendation text NOT NULL,
    comments_for_authors text NOT NULL,
    confidential_comments text,
    review_submission_date date NOT NULL,
    CONSTRAINT ck_review_overall_score_range CHECK (((overall_score >= 1) AND (overall_score <= 5))),
    CONSTRAINT ck_review_recommendation_valid CHECK ((recommendation = ANY (ARRAY['accept'::text, 'reject'::text])))
);


--
-- Name: review_review_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.review_review_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: review_review_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.review_review_id_seq OWNED BY public.review.review_id;


--
-- Name: reviewer; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.reviewer (
    reviewer_id integer NOT NULL,
    years_experience integer NOT NULL,
    CONSTRAINT ck_reviewer_years_experience_non_negative CHECK ((years_experience >= 0))
);


--
-- Name: reviewer_expertise; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.reviewer_expertise (
    reviewer_id integer NOT NULL,
    area_label text NOT NULL
);


--
-- Name: track_track_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.track_track_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: track_track_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.track_track_id_seq OWNED BY public.track.track_id;


--
-- Name: app_user user_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.app_user ALTER COLUMN user_id SET DEFAULT nextval('public.app_user_user_id_seq'::regclass);


--
-- Name: conference conference_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.conference ALTER COLUMN conference_id SET DEFAULT nextval('public.conference_conference_id_seq'::regclass);


--
-- Name: conference_session session_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.conference_session ALTER COLUMN session_id SET DEFAULT nextval('public.conference_session_session_id_seq'::regclass);


--
-- Name: paper paper_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paper ALTER COLUMN paper_id SET DEFAULT nextval('public.paper_paper_id_seq'::regclass);


--
-- Name: review review_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.review ALTER COLUMN review_id SET DEFAULT nextval('public.review_review_id_seq'::regclass);


--
-- Name: track track_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.track ALTER COLUMN track_id SET DEFAULT nextval('public.track_track_id_seq'::regclass);


--
-- Data for Name: app_user; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.app_user (user_id, given_name, surname, email, affiliation, country, phone_number) FROM stdin;
1	Arman	Armanov	arman.armanov@example.com	Nazarbayev University	Kazakhstan	+77010000001
2	Amina	Aminova	amina.aminova@example.com	Astana IT University	Kazakhstan	+77010000002
3	Dana	Serikova	dana.serikova@example.com	KBTU	Kazakhstan	+77010000003
4	Timur	Kassymov	timur.kassymov@example.com	Al-Farabi KazNU	Kazakhstan	+77010000004
5	Alina	Nurpeisova	alina.nurpeisova@example.com	Satbayev University	Kazakhstan	+77010000005
6	Nurlan	Bekov	nurlan.bekov@example.com	Nazarbayev University	Kazakhstan	+77010000006
7	Saule	Tolegenova	saule.tolegenova@example.com	ENU	Kazakhstan	+77010000007
8	Yerlan	Suleimenov	yerlan.suleimenov@example.com	KBTU	Kazakhstan	+77010000008
9	Madina	Omarova	madina.omarova@example.com	Astana IT University	Kazakhstan	+77010000009
10	Ruslan	Akhmetov	ruslan.akhmetov@example.com	SDU	Kazakhstan	+77010000010
11	Kamila	Zhaksylykova	kamila.zhaksylykova@example.com	Al-Farabi KazNU	Kazakhstan	+77010000011
12	Dias	Mukanov	dias.mukanov@example.com	Auezov University	Kazakhstan	+77010000012
\.


--
-- Data for Name: author; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.author (author_id, orcid) FROM stdin;
1	0000-0001-0001-0001
2	0000-0001-0001-0002
3	\N
4	0000-0001-0001-0004
5	0000-0001-0001-0005
10	0000-0001-0001-0010
11	\N
\.


--
-- Data for Name: author_research_area; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.author_research_area (author_id, area_label) FROM stdin;
1	Machine Learning
1	Distributed Systems
2	Computer Vision
2	Cryptography
3	Reinforcement Learning
3	Consensus Protocols
4	Databases
4	Security
5	Stream Processing
5	Cybersecurity
10	Query Optimization
10	Storage Systems
11	Graph Learning
11	Distributed Algorithms
\.


--
-- Data for Name: conference; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.conference (conference_id, name, acronym, description, city, country, start_date, end_date, submission_deadline, review_deadline) FROM stdin;
1	Astana International Computing Conference	AICC2026	Flagship computing research conference in Astana.	Astana	Kazakhstan	2026-09-15	2026-09-17	2026-06-01	2026-07-15
2	Almaty Distributed Systems Symposium	ADSS2026	Symposium on distributed computing and security in Almaty.	Almaty	Kazakhstan	2026-10-20	2026-10-22	2026-07-01	2026-08-15
3	Shymkent Applied Math Forum	SAMF2026	Annual forum on applied mathematics and optimization.	Shymkent	Kazakhstan	2026-11-10	2026-11-11	2026-08-01	2026-09-15
\.


--
-- Data for Name: conference_host; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.conference_host (conference_id, host_name) FROM stdin;
1	Nazarbayev University
1	Astana IT University
2	KBTU
2	Al-Farabi KazNU
3	Auezov University
\.


--
-- Data for Name: conference_reviewer; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.conference_reviewer (conference_id, reviewer_id) FROM stdin;
1	1
1	5
1	6
1	7
1	8
1	9
2	1
2	5
2	6
2	7
2	8
2	12
3	8
3	12
\.


--
-- Data for Name: conference_session; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.conference_session (session_id, conference_id, title, session_date, start_time, end_time, room_label, chair_id) FROM stdin;
1	1	AI Oral Session	2026-09-15	09:00:00	11:00:00	Room A101	6
2	1	Data Systems Oral Session	2026-09-16	14:00:00	16:00:00	Room B202	7
3	1	Future Trends Panel	2026-09-17	10:00:00	12:00:00	Room C303	9
4	2	Distributed Systems Oral Session	2026-10-20	10:00:00	12:00:00	Hall 1	1
\.


--
-- Data for Name: paper; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.paper (paper_id, track_id, title, abstract, submission_date, status, session_id) FROM stdin;
1	1	Sparse Transformers for Low-Resource Languages	Efficient sparse attention architectures for Turkic languages.	2026-05-10	accepted	1
2	1	Federated Medical Imaging at Scale	Privacy-preserving federated training for radiology models.	2026-05-12	accepted	1
3	1	Offline Reinforcement Learning under Distribution Shift	Conservative value estimation for safety-critical control.	2026-05-14	accepted	\N
4	2	Adaptive Learned Indexes for PostgreSQL	Integrating lightweight learned index structures into relational storage.	2026-05-15	accepted	2
5	2	Deterministic Checkpointing in Streaming Engines	Low-latency barrier alignment for stateful stream operators.	2026-05-18	under review	\N
6	2	Cost-Based Join Ordering with Cardinality Bounds	Upper-bound cardinality estimators for robust query plans.	2026-05-20	submitted	\N
7	1	Heuristic Pruning for Static Graph Neural Networks	Empirical evaluation of magnitude pruning on citation graphs.	2026-05-22	rejected	\N
8	2	Unified Lakehouse Compaction Policies	Preliminary study on compaction schedules in open table formats.	2026-05-24	withdrawn	\N
9	4	Geo-Distributed Consensus with Pipelined Leases	Reducing tail commit latency across continental WAN links.	2026-06-10	accepted	4
10	4	Erasure-Coded Object Stores with Fast Recovery	Locality-aware repair codes for regional cloud clusters.	2026-06-12	accepted	\N
11	5	Formal Verification of Zero-Trust Service Meshes	Automated policy equivalence checking for mTLS topologies.	2026-06-15	under review	\N
12	5	Post-Quantum Key Exchange on Constrained IoT Devices	Benchmarking lattice-based KEMs on ARM Cortex-M microcontrollers.	2026-06-20	submitted	\N
\.


--
-- Data for Name: paper_author; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.paper_author (paper_id, author_id, author_position, is_corresponding) FROM stdin;
1	1	1	t
1	3	2	f
2	2	1	t
2	4	2	f
3	3	1	t
4	4	1	t
4	10	2	f
5	5	1	t
6	10	1	t
6	11	2	f
7	11	1	t
8	2	1	t
8	1	2	f
9	3	1	t
9	11	2	f
10	10	1	t
11	4	1	t
12	2	1	t
\.


--
-- Data for Name: paper_keyword; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.paper_keyword (paper_id, keyword) FROM stdin;
1	transformers
1	nlp
2	computer vision
2	federated learning
3	reinforcement learning
4	postgresql
4	indexing
5	stream processing
6	query optimization
7	graph neural networks
8	data lakes
8	storage
9	consensus
9	raft
10	distributed storage
11	zero trust
11	verification
12	cryptography
12	iot
\.


--
-- Data for Name: paper_version; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.paper_version (paper_id, version_no, file_location, uploaded_at, change_note) FROM stdin;
1	1	/files/p1_v1.pdf	2026-05-10 10:00:00	Initial submission
1	2	/files/p1_v2.pdf	2026-07-25 14:30:00	Camera-ready revision
2	1	/files/p2_v1.pdf	2026-05-12 09:15:00	\N
2	2	/files/p2_v2.pdf	2026-07-26 11:00:00	Addressed reviewer comments
3	1	/files/p3_v1.pdf	2026-05-14 16:45:00	Initial submission
4	1	/files/p4_v1.pdf	2026-05-15 12:00:00	Initial draft
4	2	/files/p4_v2.pdf	2026-07-28 15:10:00	Added TPC-H benchmarks
5	1	/files/p5_v1.pdf	2026-05-18 08:30:00	\N
6	1	/files/p6_v1.pdf	2026-05-20 17:00:00	Initial submission
7	1	/files/p7_v1.pdf	2026-05-22 13:20:00	\N
8	1	/files/p8_v1.pdf	2026-05-24 11:05:00	Withdrawn by authors
9	1	/files/p9_v1.pdf	2026-06-10 10:00:00	Initial submission
9	2	/files/p9_v2.pdf	2026-08-25 16:00:00	Final camera-ready
10	1	/files/p10_v1.pdf	2026-06-12 14:15:00	\N
11	1	/files/p11_v1.pdf	2026-06-15 09:45:00	Initial submission
12	1	/files/p12_v1.pdf	2026-06-20 18:00:00	\N
\.


--
-- Data for Name: review; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.review (review_id, paper_id, reviewer_id, overall_score, recommendation, comments_for_authors, confidential_comments, review_submission_date) FROM stdin;
1	1	6	5	accept	Strong experimental methodology and clear writing.	Top paper candidate.	2026-07-01
2	2	6	4	accept	Solid privacy analysis and meaningful benchmarks.	\N	2026-07-02
3	3	6	4	accept	Well-motivated theoretical bounds.	Minor notation cleanup needed.	2026-07-03
4	4	6	5	accept	Impressive integration into PostgreSQL internals.	\N	2026-07-04
5	1	7	4	accept	Compelling speedups on real datasets.	\N	2026-07-05
6	4	7	4	accept	Good evaluation; clarify memory overhead.	Solid systems work.	2026-07-06
7	5	7	3	accept	Promising checkpointing design; needs failure recovery plots.	\N	2026-07-07
8	2	8	4	accept	Well-structured federated learning pipeline.	\N	2026-07-08
9	7	8	2	reject	Insufficient novelty compared to prior pruning baselines.	Weak empirical justification.	2026-07-09
10	9	1	5	accept	Excellent WAN latency reductions and clean proof.	Strong accept.	2026-08-01
11	10	1	4	accept	Practical erasure-coding recovery improvement.	\N	2026-08-02
12	11	5	3	accept	Good formal model; expand scalability evaluation.	\N	2026-08-05
\.


--
-- Data for Name: reviewer; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.reviewer (reviewer_id, years_experience) FROM stdin;
1	8
5	5
6	12
7	9
8	6
9	3
12	0
\.


--
-- Data for Name: reviewer_expertise; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.reviewer_expertise (reviewer_id, area_label) FROM stdin;
1	Distributed Systems
1	Machine Learning
5	Cybersecurity
5	Stream Processing
6	Artificial Intelligence
6	Database Systems
7	Data Engineering
7	Machine Learning
8	Computer Vision
8	Quantum Computing
9	Cloud Computing
9	HCI
12	Applied Mathematics
12	Optimization
\.


--
-- Data for Name: track; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.track (track_id, conference_id, name, description, research_area, coordinator_id) FROM stdin;
1	1	AI & Machine Learning	Machine learning theory and applications.	Artificial Intelligence	6
2	1	Data Systems	Databases, indexing, and stream processing.	Database Systems	7
3	1	Quantum Computing	Emerging quantum algorithms and hardware.	Quantum Computing	8
4	2	Distributed Computing	Fault-tolerant distributed algorithms and storage.	Distributed Systems	1
5	2	Cybersecurity	Applied cryptography and network security.	Cybersecurity	5
6	3	Applied Mathematics	Numerical analysis and optimization.	Applied Mathematics	12
\.


--
-- Name: app_user_user_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.app_user_user_id_seq', 12, true);


--
-- Name: conference_conference_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.conference_conference_id_seq', 3, true);


--
-- Name: conference_session_session_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.conference_session_session_id_seq', 4, true);


--
-- Name: paper_paper_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.paper_paper_id_seq', 12, true);


--
-- Name: review_review_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.review_review_id_seq', 12, true);


--
-- Name: track_track_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.track_track_id_seq', 6, true);


--
-- Name: app_user app_user_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.app_user
    ADD CONSTRAINT app_user_pkey PRIMARY KEY (user_id);


--
-- Name: author author_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.author
    ADD CONSTRAINT author_pkey PRIMARY KEY (author_id);


--
-- Name: author_research_area author_research_area_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.author_research_area
    ADD CONSTRAINT author_research_area_pkey PRIMARY KEY (author_id, area_label);


--
-- Name: conference_host conference_host_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.conference_host
    ADD CONSTRAINT conference_host_pkey PRIMARY KEY (conference_id, host_name);


--
-- Name: conference conference_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.conference
    ADD CONSTRAINT conference_pkey PRIMARY KEY (conference_id);


--
-- Name: conference_reviewer conference_reviewer_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.conference_reviewer
    ADD CONSTRAINT conference_reviewer_pkey PRIMARY KEY (conference_id, reviewer_id);


--
-- Name: conference_session conference_session_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.conference_session
    ADD CONSTRAINT conference_session_pkey PRIMARY KEY (session_id);


--
-- Name: paper_author paper_author_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paper_author
    ADD CONSTRAINT paper_author_pkey PRIMARY KEY (paper_id, author_id);


--
-- Name: paper_keyword paper_keyword_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paper_keyword
    ADD CONSTRAINT paper_keyword_pkey PRIMARY KEY (paper_id, keyword);


--
-- Name: paper paper_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paper
    ADD CONSTRAINT paper_pkey PRIMARY KEY (paper_id);


--
-- Name: paper_version paper_version_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paper_version
    ADD CONSTRAINT paper_version_pkey PRIMARY KEY (paper_id, version_no);


--
-- Name: review review_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.review
    ADD CONSTRAINT review_pkey PRIMARY KEY (review_id);


--
-- Name: reviewer_expertise reviewer_expertise_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reviewer_expertise
    ADD CONSTRAINT reviewer_expertise_pkey PRIMARY KEY (reviewer_id, area_label);


--
-- Name: reviewer reviewer_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reviewer
    ADD CONSTRAINT reviewer_pkey PRIMARY KEY (reviewer_id);


--
-- Name: track track_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.track
    ADD CONSTRAINT track_pkey PRIMARY KEY (track_id);


--
-- Name: app_user uq_app_user_email; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.app_user
    ADD CONSTRAINT uq_app_user_email UNIQUE (email);


--
-- Name: paper_author uq_paper_author_position; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paper_author
    ADD CONSTRAINT uq_paper_author_position UNIQUE (paper_id, author_position);


--
-- Name: review uq_review_paper_reviewer; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.review
    ADD CONSTRAINT uq_review_paper_reviewer UNIQUE (paper_id, reviewer_id);


--
-- Name: author author_author_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.author
    ADD CONSTRAINT author_author_id_fkey FOREIGN KEY (author_id) REFERENCES public.app_user(user_id) ON DELETE CASCADE;


--
-- Name: author_research_area author_research_area_author_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.author_research_area
    ADD CONSTRAINT author_research_area_author_id_fkey FOREIGN KEY (author_id) REFERENCES public.author(author_id) ON DELETE CASCADE;


--
-- Name: conference_host conference_host_conference_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.conference_host
    ADD CONSTRAINT conference_host_conference_id_fkey FOREIGN KEY (conference_id) REFERENCES public.conference(conference_id) ON DELETE CASCADE;


--
-- Name: conference_reviewer conference_reviewer_conference_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.conference_reviewer
    ADD CONSTRAINT conference_reviewer_conference_id_fkey FOREIGN KEY (conference_id) REFERENCES public.conference(conference_id) ON DELETE CASCADE;


--
-- Name: conference_reviewer conference_reviewer_reviewer_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.conference_reviewer
    ADD CONSTRAINT conference_reviewer_reviewer_id_fkey FOREIGN KEY (reviewer_id) REFERENCES public.reviewer(reviewer_id) ON DELETE CASCADE;


--
-- Name: conference_session conference_session_chair_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.conference_session
    ADD CONSTRAINT conference_session_chair_id_fkey FOREIGN KEY (chair_id) REFERENCES public.reviewer(reviewer_id) ON DELETE RESTRICT;


--
-- Name: conference_session conference_session_conference_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.conference_session
    ADD CONSTRAINT conference_session_conference_id_fkey FOREIGN KEY (conference_id) REFERENCES public.conference(conference_id) ON DELETE RESTRICT;


--
-- Name: paper_author paper_author_author_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paper_author
    ADD CONSTRAINT paper_author_author_id_fkey FOREIGN KEY (author_id) REFERENCES public.author(author_id) ON DELETE RESTRICT;


--
-- Name: paper_author paper_author_paper_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paper_author
    ADD CONSTRAINT paper_author_paper_id_fkey FOREIGN KEY (paper_id) REFERENCES public.paper(paper_id) ON DELETE CASCADE;


--
-- Name: paper_keyword paper_keyword_paper_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paper_keyword
    ADD CONSTRAINT paper_keyword_paper_id_fkey FOREIGN KEY (paper_id) REFERENCES public.paper(paper_id) ON DELETE CASCADE;


--
-- Name: paper paper_session_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paper
    ADD CONSTRAINT paper_session_id_fkey FOREIGN KEY (session_id) REFERENCES public.conference_session(session_id) ON DELETE SET NULL;


--
-- Name: paper paper_track_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paper
    ADD CONSTRAINT paper_track_id_fkey FOREIGN KEY (track_id) REFERENCES public.track(track_id) ON DELETE RESTRICT;


--
-- Name: paper_version paper_version_paper_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.paper_version
    ADD CONSTRAINT paper_version_paper_id_fkey FOREIGN KEY (paper_id) REFERENCES public.paper(paper_id) ON DELETE CASCADE;


--
-- Name: review review_paper_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.review
    ADD CONSTRAINT review_paper_id_fkey FOREIGN KEY (paper_id) REFERENCES public.paper(paper_id) ON DELETE CASCADE;


--
-- Name: review review_reviewer_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.review
    ADD CONSTRAINT review_reviewer_id_fkey FOREIGN KEY (reviewer_id) REFERENCES public.reviewer(reviewer_id) ON DELETE RESTRICT;


--
-- Name: reviewer_expertise reviewer_expertise_reviewer_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reviewer_expertise
    ADD CONSTRAINT reviewer_expertise_reviewer_id_fkey FOREIGN KEY (reviewer_id) REFERENCES public.reviewer(reviewer_id) ON DELETE CASCADE;


--
-- Name: reviewer reviewer_reviewer_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reviewer
    ADD CONSTRAINT reviewer_reviewer_id_fkey FOREIGN KEY (reviewer_id) REFERENCES public.app_user(user_id) ON DELETE CASCADE;


--
-- Name: track track_conference_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.track
    ADD CONSTRAINT track_conference_id_fkey FOREIGN KEY (conference_id) REFERENCES public.conference(conference_id) ON DELETE RESTRICT;


--
-- Name: track track_coordinator_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.track
    ADD CONSTRAINT track_coordinator_id_fkey FOREIGN KEY (coordinator_id) REFERENCES public.reviewer(reviewer_id) ON DELETE RESTRICT;


--
-- PostgreSQL database dump complete
--

\unrestrict uf4RFR70PXfGzQUvdx5Ackjbc6Hiyyj6ZYM3dzUpzNe9OJTSQq6ydqag9IxKhKO

