--
-- PostgreSQL database dump
--

\restrict 5627z2WjuzTYaJccS6hbiDvle46c9rDfKa26xyJeyj22gRtd8Ggb9GUU8310Gpe

-- Dumped from database version 15.17
-- Dumped by pg_dump version 15.17

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

DROP DATABASE IF EXISTS auramarket_auth;
--
-- Name: auramarket_auth; Type: DATABASE; Schema: -; Owner: postgres
--

CREATE DATABASE auramarket_auth WITH TEMPLATE = template0 ENCODING = 'UTF8' LOCALE_PROVIDER = libc LOCALE = 'en_US.utf8';


ALTER DATABASE auramarket_auth OWNER TO postgres;

\unrestrict 5627z2WjuzTYaJccS6hbiDvle46c9rDfKa26xyJeyj22gRtd8Ggb9GUU8310Gpe
\connect auramarket_auth
\restrict 5627z2WjuzTYaJccS6hbiDvle46c9rDfKa26xyJeyj22gRtd8Ggb9GUU8310Gpe

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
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
-- Name: acheteur_historique; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.acheteur_historique (
    acheteur_id uuid NOT NULL,
    historique character varying(255)
);


ALTER TABLE public.acheteur_historique OWNER TO postgres;

--
-- Name: acheteurs; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.acheteurs (
    id uuid NOT NULL
);


ALTER TABLE public.acheteurs OWNER TO postgres;

--
-- Name: utilisateurs; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.utilisateurs (
    id uuid NOT NULL,
    email character varying(255) NOT NULL,
    mdp_hash character varying(255) NOT NULL,
    role character varying(255) NOT NULL,
    CONSTRAINT utilisateurs_role_check CHECK (((role)::text = ANY ((ARRAY['VENDEUR'::character varying, 'ACHETEUR'::character varying, 'SUPERVISEUR'::character varying])::text[])))
);


ALTER TABLE public.utilisateurs OWNER TO postgres;

--
-- Name: vendeurs; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.vendeurs (
    score_reputation real NOT NULL,
    id uuid NOT NULL
);


ALTER TABLE public.vendeurs OWNER TO postgres;

--
-- Data for Name: acheteur_historique; Type: TABLE DATA; Schema: public; Owner: postgres
--



--
-- Data for Name: acheteurs; Type: TABLE DATA; Schema: public; Owner: postgres
--

INSERT INTO public.acheteurs VALUES ('ec96e64d-9fa6-4952-a98d-d73d18704d96');


--
-- Data for Name: utilisateurs; Type: TABLE DATA; Schema: public; Owner: postgres
--

INSERT INTO public.utilisateurs VALUES ('a0000000-0000-0000-0000-000000000001', 'admin@auramarket.com', '\\\', 'SUPERVISEUR');
INSERT INTO public.utilisateurs VALUES ('a0000000-0000-0000-0000-000000000002', 'vendeur@auramarket.com', '\\\', 'VENDEUR');
INSERT INTO public.utilisateurs VALUES ('a0000000-0000-0000-0000-000000000003', 'acheteur@auramarket.com', '\\\', 'ACHETEUR');
INSERT INTO public.utilisateurs VALUES ('ec96e64d-9fa6-4952-a98d-d73d18704d96', 'zaka@gmail.com', '$2a$10$tTAB8j8HU//YuXQCa2EXyOMXE0jpwT641Uj8E3Hb00FwQ5Mj32b6O', 'ACHETEUR');


--
-- Data for Name: vendeurs; Type: TABLE DATA; Schema: public; Owner: postgres
--



--
-- Name: acheteurs acheteurs_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.acheteurs
    ADD CONSTRAINT acheteurs_pkey PRIMARY KEY (id);


--
-- Name: utilisateurs uk_6ldvumu3hqvnmmxy1b6lsxwqy; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.utilisateurs
    ADD CONSTRAINT uk_6ldvumu3hqvnmmxy1b6lsxwqy UNIQUE (email);


--
-- Name: utilisateurs utilisateurs_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.utilisateurs
    ADD CONSTRAINT utilisateurs_pkey PRIMARY KEY (id);


--
-- Name: vendeurs vendeurs_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.vendeurs
    ADD CONSTRAINT vendeurs_pkey PRIMARY KEY (id);


--
-- Name: vendeurs fk7mhq9q4w212666vanqnx3ls3; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.vendeurs
    ADD CONSTRAINT fk7mhq9q4w212666vanqnx3ls3 FOREIGN KEY (id) REFERENCES public.utilisateurs(id);


--
-- Name: acheteurs fkgtpvnvkltw2uj8r1aadtvtpc6; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.acheteurs
    ADD CONSTRAINT fkgtpvnvkltw2uj8r1aadtvtpc6 FOREIGN KEY (id) REFERENCES public.utilisateurs(id);


--
-- Name: acheteur_historique fklrne63dymyke2jey1xj1o1169; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.acheteur_historique
    ADD CONSTRAINT fklrne63dymyke2jey1xj1o1169 FOREIGN KEY (acheteur_id) REFERENCES public.acheteurs(id);


--
-- PostgreSQL database dump complete
--

\unrestrict 5627z2WjuzTYaJccS6hbiDvle46c9rDfKa26xyJeyj22gRtd8Ggb9GUU8310Gpe

