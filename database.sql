--
-- PostgreSQL database dump
--

\restrict 2BZTqIsbUfWtetxSB6Fdgm1fzbw4GKIFgvaEjUe4uPOai2uieZdePUwn6BjPkTF

-- Dumped from database version 17.10
-- Dumped by pg_dump version 17.10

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

--
-- Name: meal_category; Type: DOMAIN; Schema: public; Owner: -
--

CREATE DOMAIN public.meal_category AS character varying(20)
	CONSTRAINT meal_category_check CHECK (((VALUE)::text = ANY ((ARRAY['завтрак'::character varying, 'обед'::character varying, 'ужин'::character varying])::text[])));


--
-- Name: participant_role; Type: DOMAIN; Schema: public; Owner: -
--

CREATE DOMAIN public.participant_role AS character varying(20)
	CONSTRAINT participant_role_check CHECK (((VALUE)::text = ANY ((ARRAY['организатор'::character varying, 'участник'::character varying])::text[])));


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: eateries; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.eateries (
    id integer NOT NULL,
    name character varying(100) NOT NULL,
    cuisine character varying(40) NOT NULL,
    address character varying(200) NOT NULL
);


--
-- Name: eateries_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.eateries ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.eateries_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: lodgings; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.lodgings (
    id integer NOT NULL,
    name character varying(100) NOT NULL,
    city character varying(80) NOT NULL,
    address character varying(200) NOT NULL
);


--
-- Name: lodgings_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.lodgings ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.lodgings_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: meals; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.meals (
    trip_id integer NOT NULL,
    eatery_id integer NOT NULL,
    eaten_on date NOT NULL,
    meal_type public.meal_category NOT NULL
);


--
-- Name: places; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.places (
    id integer NOT NULL,
    name character varying(100) NOT NULL,
    city character varying(80) NOT NULL,
    address character varying(200) NOT NULL
);


--
-- Name: places_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.places ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.places_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: stays; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.stays (
    trip_id integer NOT NULL,
    lodging_id integer NOT NULL,
    check_in timestamp without time zone NOT NULL,
    check_out timestamp without time zone NOT NULL,
    CONSTRAINT stay_times CHECK ((check_out > check_in))
);


--
-- Name: trip_members; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.trip_members (
    trip_id integer NOT NULL,
    user_id integer NOT NULL,
    role public.participant_role NOT NULL
);


--
-- Name: trips; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.trips (
    id integer NOT NULL,
    title character varying(150) NOT NULL,
    starts_on date NOT NULL,
    ends_on date NOT NULL,
    CONSTRAINT trip_dates CHECK ((ends_on >= starts_on))
);


--
-- Name: trips_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.trips ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.trips_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: users; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.users (
    id integer NOT NULL,
    name character varying(100) NOT NULL,
    phone character varying(20) NOT NULL
);


--
-- Name: users_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.users ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.users_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: visits; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.visits (
    trip_id integer NOT NULL,
    place_id integer NOT NULL,
    visited_on date NOT NULL
);


--
-- Data for Name: eateries; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.eateries OVERRIDING SYSTEM VALUE VALUES (1, 'Семейное кафе Сочи', 'Русская', 'Сочи, центр');
INSERT INTO public.eateries OVERRIDING SYSTEM VALUE VALUES (2, 'Кафе у моря', 'Европейская', 'Сочи, набережная');
INSERT INTO public.eateries OVERRIDING SYSTEM VALUE VALUES (3, 'Кафе у озера Рица', 'Кавказская', 'Абхазия, озеро Рица');


--
-- Data for Name: lodgings; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.lodgings OVERRIDING SYSTEM VALUE VALUES (1, 'Жемчужина', 'Сочи', 'ул. Черноморская, 3');


--
-- Data for Name: meals; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.meals VALUES (1, 2, '2026-08-13', 'ужин');
INSERT INTO public.meals VALUES (1, 1, '2026-08-12', 'обед');
INSERT INTO public.meals VALUES (2, 3, '2026-08-15', 'обед');


--
-- Data for Name: places; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.places OVERRIDING SYSTEM VALUE VALUES (1, 'Морской вокзал', 'Сочи', 'ул. Войкова, 1');
INSERT INTO public.places OVERRIDING SYSTEM VALUE VALUES (2, 'Пляж Ривьера', 'Сочи', 'район парка Ривьера');
INSERT INTO public.places OVERRIDING SYSTEM VALUE VALUES (3, 'Олимпийский парк', 'Сириус', 'Олимпийский проспект');
INSERT INTO public.places OVERRIDING SYSTEM VALUE VALUES (4, 'Дендрарий', 'Сочи', 'Курортный проспект, 74');
INSERT INTO public.places OVERRIDING SYSTEM VALUE VALUES (5, 'Гегский водопад', 'Гагрский район', 'Гегское ущелье');
INSERT INTO public.places OVERRIDING SYSTEM VALUE VALUES (6, 'Озеро Рица', 'Гудаутский район', 'Рицинский национальный парк');


--
-- Data for Name: stays; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.stays VALUES (1, 1, '2026-08-12 14:00:00', '2026-08-14 12:00:00');


--
-- Data for Name: trip_members; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.trip_members VALUES (1, 1, 'организатор');
INSERT INTO public.trip_members VALUES (2, 1, 'организатор');
INSERT INTO public.trip_members VALUES (1, 2, 'участник');
INSERT INTO public.trip_members VALUES (2, 2, 'участник');
INSERT INTO public.trip_members VALUES (1, 3, 'участник');
INSERT INTO public.trip_members VALUES (2, 3, 'участник');
INSERT INTO public.trip_members VALUES (1, 4, 'участник');
INSERT INTO public.trip_members VALUES (2, 4, 'участник');
INSERT INTO public.trip_members VALUES (1, 5, 'участник');
INSERT INTO public.trip_members VALUES (2, 5, 'участник');


--
-- Data for Name: trips; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.trips OVERRIDING SYSTEM VALUE VALUES (1, 'Выходные в Сочи', '2026-08-12', '2026-08-14');
INSERT INTO public.trips OVERRIDING SYSTEM VALUE VALUES (2, 'День в Абхазии', '2026-08-15', '2026-08-15');


--
-- Data for Name: users; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.users OVERRIDING SYSTEM VALUE VALUES (1, 'Цицорина Анна', '+70000000001');
INSERT INTO public.users OVERRIDING SYSTEM VALUE VALUES (2, 'Цицорина Ирина', '+70000000002');
INSERT INTO public.users OVERRIDING SYSTEM VALUE VALUES (3, 'Цицорин Владимир', '+70000000003');
INSERT INTO public.users OVERRIDING SYSTEM VALUE VALUES (4, 'Галяпина Людмила', '+70000000004');
INSERT INTO public.users OVERRIDING SYSTEM VALUE VALUES (5, 'Цицорина София', '+70000000005');


--
-- Data for Name: visits; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.visits VALUES (1, 1, '2026-08-12');
INSERT INTO public.visits VALUES (1, 2, '2026-08-14');
INSERT INTO public.visits VALUES (1, 2, '2026-08-12');
INSERT INTO public.visits VALUES (1, 3, '2026-08-13');
INSERT INTO public.visits VALUES (1, 4, '2026-08-14');
INSERT INTO public.visits VALUES (2, 5, '2026-08-15');
INSERT INTO public.visits VALUES (2, 6, '2026-08-15');


--
-- Name: eateries_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.eateries_id_seq', 3, true);


--
-- Name: lodgings_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.lodgings_id_seq', 1, true);


--
-- Name: places_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.places_id_seq', 6, true);


--
-- Name: trips_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.trips_id_seq', 3, true);


--
-- Name: users_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.users_id_seq', 5, true);


--
-- Name: eateries eateries_name_address_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.eateries
    ADD CONSTRAINT eateries_name_address_key UNIQUE (name, address);


--
-- Name: eateries eateries_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.eateries
    ADD CONSTRAINT eateries_pkey PRIMARY KEY (id);


--
-- Name: lodgings lodgings_name_city_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lodgings
    ADD CONSTRAINT lodgings_name_city_key UNIQUE (name, city);


--
-- Name: lodgings lodgings_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lodgings
    ADD CONSTRAINT lodgings_pkey PRIMARY KEY (id);


--
-- Name: meals meals_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.meals
    ADD CONSTRAINT meals_pkey PRIMARY KEY (trip_id, eatery_id, eaten_on, meal_type);


--
-- Name: places places_name_city_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.places
    ADD CONSTRAINT places_name_city_key UNIQUE (name, city);


--
-- Name: places places_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.places
    ADD CONSTRAINT places_pkey PRIMARY KEY (id);


--
-- Name: stays stays_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.stays
    ADD CONSTRAINT stays_pkey PRIMARY KEY (trip_id, lodging_id, check_in);


--
-- Name: trip_members trip_members_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.trip_members
    ADD CONSTRAINT trip_members_pkey PRIMARY KEY (trip_id, user_id);


--
-- Name: trips trips_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.trips
    ADD CONSTRAINT trips_pkey PRIMARY KEY (id);


--
-- Name: users users_phone_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_phone_key UNIQUE (phone);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- Name: visits visits_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.visits
    ADD CONSTRAINT visits_pkey PRIMARY KEY (trip_id, place_id, visited_on);


--
-- Name: meals meals_eatery_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.meals
    ADD CONSTRAINT meals_eatery_id_fkey FOREIGN KEY (eatery_id) REFERENCES public.eateries(id) ON DELETE RESTRICT;


--
-- Name: meals meals_trip_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.meals
    ADD CONSTRAINT meals_trip_id_fkey FOREIGN KEY (trip_id) REFERENCES public.trips(id) ON DELETE RESTRICT;


--
-- Name: stays stays_lodging_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.stays
    ADD CONSTRAINT stays_lodging_id_fkey FOREIGN KEY (lodging_id) REFERENCES public.lodgings(id) ON DELETE RESTRICT;


--
-- Name: stays stays_trip_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.stays
    ADD CONSTRAINT stays_trip_id_fkey FOREIGN KEY (trip_id) REFERENCES public.trips(id) ON DELETE RESTRICT;


--
-- Name: trip_members trip_members_trip_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.trip_members
    ADD CONSTRAINT trip_members_trip_id_fkey FOREIGN KEY (trip_id) REFERENCES public.trips(id) ON DELETE RESTRICT;


--
-- Name: trip_members trip_members_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.trip_members
    ADD CONSTRAINT trip_members_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE RESTRICT;


--
-- Name: visits visits_place_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.visits
    ADD CONSTRAINT visits_place_id_fkey FOREIGN KEY (place_id) REFERENCES public.places(id) ON DELETE RESTRICT;


--
-- Name: visits visits_trip_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.visits
    ADD CONSTRAINT visits_trip_id_fkey FOREIGN KEY (trip_id) REFERENCES public.trips(id) ON DELETE RESTRICT;


--
-- PostgreSQL database dump complete
--

\unrestrict 2BZTqIsbUfWtetxSB6Fdgm1fzbw4GKIFgvaEjUe4uPOai2uieZdePUwn6BjPkTF

