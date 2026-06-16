--
-- PostgreSQL database dump
--

\restrict e5Z6lLXpFZ7NXuEueDICZOJlt0H2jo3lOb2QjmjYvDSqcdcppAQpH2sDByx3ENl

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

DROP DATABASE IF EXISTS auramarket_negotiation;
--
-- Name: auramarket_negotiation; Type: DATABASE; Schema: -; Owner: postgres
--

CREATE DATABASE auramarket_negotiation WITH TEMPLATE = template0 ENCODING = 'UTF8' LOCALE_PROVIDER = libc LOCALE = 'en_US.utf8';


ALTER DATABASE auramarket_negotiation OWNER TO postgres;

\unrestrict e5Z6lLXpFZ7NXuEueDICZOJlt0H2jo3lOb2QjmjYvDSqcdcppAQpH2sDByx3ENl
\connect auramarket_negotiation
\restrict e5Z6lLXpFZ7NXuEueDICZOJlt0H2jo3lOb2QjmjYvDSqcdcppAQpH2sDByx3ENl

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
-- Name: messages_negociation; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.messages_negociation (
    id uuid NOT NULL,
    negociation_id uuid,
    sender character varying(50),
    content text,
    price double precision,
    "timestamp" timestamp without time zone DEFAULT now(),
    seen_at timestamp(6) without time zone,
    seen boolean DEFAULT false
);


ALTER TABLE public.messages_negociation OWNER TO postgres;

--
-- Name: negociations; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.negociations (
    id uuid NOT NULL,
    acheteur_id uuid,
    offre_id uuid,
    prix_final double precision NOT NULL,
    rounds integer NOT NULL,
    produit_id uuid,
    prix_initial double precision,
    status character varying(255),
    vendeur_id uuid,
    date_creation timestamp without time zone DEFAULT now(),
    date_update timestamp without time zone DEFAULT now(),
    date timestamp without time zone,
    mode character varying(255)
);


ALTER TABLE public.negociations OWNER TO postgres;

--
-- Data for Name: messages_negociation; Type: TABLE DATA; Schema: public; Owner: postgres
--

INSERT INTO public.messages_negociation VALUES ('9907495e-d349-4108-8af5-a6fba6cf9822', 'bc6cf121-17ac-445b-9343-d547e3a48d6e', 'SYSTEM', '🎉 🎉 Accord trouvé automatiquement ! Prix final : 650.00 MAD.', 650, '2026-05-19 15:22:22.169', '2026-05-19 17:21:16.267383', true);
INSERT INTO public.messages_negociation VALUES ('8e54ca0e-c117-4aff-b376-3a1aebb0b6c4', 'bc6cf121-17ac-445b-9343-d547e3a48d6e', 'SYSTEM', '🎉 Le vendeur a accepté l''offre de 650.0 MAD.', 650, '2026-05-19 15:22:18.360601', '2026-05-19 17:21:16.266181', true);
INSERT INTO public.messages_negociation VALUES ('88322d36-4a6f-4492-a994-e1ed38df7bfa', '757aa5b6-5ae1-4861-9444-edaaba87e2ce', 'SYSTEM', 'La négociation a commencé.', 759.39, '2026-06-12 21:49:57.529695', '2026-06-12 21:50:00.1719', true);
INSERT INTO public.messages_negociation VALUES ('b3a1411b-b5c6-404d-a663-5e6d2d96af38', '757aa5b6-5ae1-4861-9444-edaaba87e2ce', 'SYSTEM', '🤖 L''acheteur a lancé une négociation automatique avec un budget de 520 MAD.', 0, '2026-06-12 21:50:31.412031', '2026-06-12 21:50:31.518807', true);
INSERT INTO public.messages_negociation VALUES ('418ac982-db25-428e-85be-ddbb8482b1ee', '757aa5b6-5ae1-4861-9444-edaaba87e2ce', 'SYSTEM', '🎉 Le vendeur a accepté l''offre de 520.0 MAD.', 520, '2026-06-12 21:50:31.734895', '2026-06-12 22:09:35.314805', true);
INSERT INTO public.messages_negociation VALUES ('d51d91da-21c2-4cef-a297-9aa3b81a64ab', '757aa5b6-5ae1-4861-9444-edaaba87e2ce', 'SYSTEM', '🎉 🎉 Accord trouvé automatiquement ! Prix final : 520.00 MAD.', 520, '2026-06-12 21:50:36.055', '2026-06-12 22:09:35.329893', true);
INSERT INTO public.messages_negociation VALUES ('5b97bd10-6847-47ac-ade5-cb95b3cbaffc', 'dcdb9815-95a2-4232-a0a4-4a34d92f3c6b', 'SYSTEM', '🤖 L''acheteur a lancé une négociation automatique avec un budget de 1000 MAD.', 0, '2026-06-13 10:46:15.397794', '2026-06-13 10:46:15.494363', true);
INSERT INTO public.messages_negociation VALUES ('fc242399-ac53-4a33-aeec-7e77aa21ebc3', '613801c7-c0ba-4cdc-af51-c58c3237b5c9', 'SYSTEM', 'La négociation a commencé.', 1199, '2026-06-13 10:35:57.900174', '2026-06-13 10:36:00.683576', true);
INSERT INTO public.messages_negociation VALUES ('09175917-83dc-4276-b881-20730a4b2af4', '613801c7-c0ba-4cdc-af51-c58c3237b5c9', 'SYSTEM', 'Votre budget de 100 MAD est inférieur au prix minimum acceptable. La négociation automatique ne peut pas aboutir.', 1199, '2026-06-13 10:36:06.084', NULL, false);
INSERT INTO public.messages_negociation VALUES ('5350b325-3fa1-498a-9f39-5fbcc576cc9b', '613801c7-c0ba-4cdc-af51-c58c3237b5c9', 'SYSTEM', 'Votre budget de 700 MAD est inférieur au prix minimum acceptable. La négociation automatique ne peut pas aboutir.', 1199, '2026-06-13 10:36:14.943', NULL, false);
INSERT INTO public.messages_negociation VALUES ('8891bc1a-d972-429d-aed7-43a7eefcbe81', '613801c7-c0ba-4cdc-af51-c58c3237b5c9', 'SYSTEM', 'Votre budget de 750 MAD est inférieur au prix minimum acceptable. La négociation automatique ne peut pas aboutir.', 1199, '2026-06-13 10:36:27.308', NULL, false);
INSERT INTO public.messages_negociation VALUES ('d6db0571-db46-47d4-b519-6703a47f2645', '613801c7-c0ba-4cdc-af51-c58c3237b5c9', 'SYSTEM', '❌ La négociation a été fermée après 3 budgets invalides.', 1199, '2026-06-13 10:36:26.153479', NULL, false);
INSERT INTO public.messages_negociation VALUES ('de8f05ca-ba6f-4ecb-b6df-d5e7af1979c4', 'dcdb9815-95a2-4232-a0a4-4a34d92f3c6b', 'SYSTEM', 'La négociation a commencé.', 1199, '2026-06-13 10:36:35.146197', '2026-06-13 10:36:35.523634', true);
INSERT INTO public.messages_negociation VALUES ('6faf4096-ae72-4446-8865-6a0e2e2162c5', 'dcdb9815-95a2-4232-a0a4-4a34d92f3c6b', 'SYSTEM', '🤖 L''acheteur a lancé une négociation automatique avec un budget de 850 MAD.', 0, '2026-06-13 10:36:55.674189', '2026-06-13 10:36:55.779333', true);
INSERT INTO public.messages_negociation VALUES ('fe88833e-c91e-43e2-8bec-e38f3b70b60b', 'dcdb9815-95a2-4232-a0a4-4a34d92f3c6b', 'SYSTEM', 'Votre budget de 800 MAD est inférieur au prix minimum acceptable. La négociation automatique ne peut pas aboutir.', 1199, '2026-06-13 10:36:45.59', '2026-06-13 10:36:55.792669', true);
INSERT INTO public.messages_negociation VALUES ('fee32b77-df54-42ae-b798-37a6b9330c0d', 'dcdb9815-95a2-4232-a0a4-4a34d92f3c6b', 'SYSTEM', '❌ Aucun accord automatique n''a pu être trouvé dans votre budget. Dernière proposition du vendeur : 1110.00 MAD.', 1110, '2026-06-13 10:37:01.267', '2026-06-13 10:37:31.809945', true);
INSERT INTO public.messages_negociation VALUES ('d32b34d4-b8de-4ce0-ae84-3db89beb06c6', 'dcdb9815-95a2-4232-a0a4-4a34d92f3c6b', 'SYSTEM', '🤖 L''acheteur a lancé une négociation automatique avec un budget de 850 MAD.', 0, '2026-06-13 10:37:42.997938', '2026-06-13 10:37:43.084573', true);
INSERT INTO public.messages_negociation VALUES ('d2a32049-c93e-4ed7-b631-ee9c9c36710b', 'dcdb9815-95a2-4232-a0a4-4a34d92f3c6b', 'SYSTEM', '🤖 L''acheteur a lancé une négociation automatique avec un budget de 900 MAD.', 0, '2026-06-13 10:37:54.670053', '2026-06-13 10:37:54.746501', true);
INSERT INTO public.messages_negociation VALUES ('b2c81562-f31e-4572-89fd-88e9a97e693c', 'dcdb9815-95a2-4232-a0a4-4a34d92f3c6b', 'SYSTEM', '🤖 L''acheteur a lancé une négociation automatique avec un budget de 1000 MAD.', 0, '2026-06-13 10:39:33.118532', '2026-06-13 10:39:33.229202', true);
INSERT INTO public.messages_negociation VALUES ('c4c430ec-8417-4d8d-a2ec-95f18db6c34c', 'dcdb9815-95a2-4232-a0a4-4a34d92f3c6b', 'SYSTEM', 'Votre budget de 800 MAD est inférieur au prix minimum acceptable. La négociation automatique ne peut pas aboutir.', 1199, '2026-06-13 10:46:11.929', '2026-06-13 10:46:15.473756', true);
INSERT INTO public.messages_negociation VALUES ('5ae1a0c9-5a4e-4f82-9e56-5a80bdff257a', 'dcdb9815-95a2-4232-a0a4-4a34d92f3c6b', 'SYSTEM', '🎉 🎉 Accord trouvé automatiquement ! Prix final : 1000.00 MAD.', 1000, '2026-06-13 10:46:20.054', '2026-06-13 11:39:16.670883', true);
INSERT INTO public.messages_negociation VALUES ('7b82a4e5-5f22-47b5-afc0-529b2c6d8390', 'dcdb9815-95a2-4232-a0a4-4a34d92f3c6b', 'SYSTEM', '🎉 Le vendeur a accepté l''offre de 1000.0 MAD.', 1000, '2026-06-13 10:46:15.882107', '2026-06-13 11:39:16.671544', true);
INSERT INTO public.messages_negociation VALUES ('719b6777-48a7-4d95-9552-d4a79eaf3b1d', '356d9753-4e33-4cff-bb02-139b7d3a2a51', 'SYSTEM', 'La négociation a commencé.', 1399, '2026-06-13 11:48:30.435695', '2026-06-13 11:48:36.828543', true);
INSERT INTO public.messages_negociation VALUES ('80fa26b6-df61-4317-83f5-2423f672b2bc', '356d9753-4e33-4cff-bb02-139b7d3a2a51', 'VENDEUR', 'Bonjour ! Je suis l''agent en charge de ce produit. Quel prix souhaiteriez-vous proposer ?', 1399, '2026-06-13 11:48:30.778479', '2026-06-13 11:48:36.826407', true);
INSERT INTO public.messages_negociation VALUES ('74d04a47-5f5d-4efe-88bb-72c82cc33f22', 'e453485e-1b5a-43dc-a06c-fafce4afe5e0', 'SYSTEM', 'La négociation a commencé.', 1099, '2026-06-13 11:49:31.572171', '2026-06-13 11:49:37.023228', true);
INSERT INTO public.messages_negociation VALUES ('1318677f-90c5-415d-b82a-cfb9a13f5cbb', 'e453485e-1b5a-43dc-a06c-fafce4afe5e0', 'VENDEUR', 'Le prix actuel du produit est 1099 MAD au lieu de 1199. Quel prix souhaitez-vous proposer ?', 1099, '2026-06-13 11:49:31.638949', '2026-06-13 11:49:37.041529', true);
INSERT INTO public.messages_negociation VALUES ('11284332-0889-4774-8d0a-aac01b182b5f', 'e453485e-1b5a-43dc-a06c-fafce4afe5e0', 'SYSTEM', '🤖 L''acheteur a lancé une négociation automatique avec un budget de 1200 MAD.', 0, '2026-06-13 11:49:57.778067', '2026-06-13 11:49:57.99597', true);
INSERT INTO public.messages_negociation VALUES ('2254b878-02f3-4bb4-af8b-0cb4d90eca54', 'e453485e-1b5a-43dc-a06c-fafce4afe5e0', 'SYSTEM', '🎉 Le vendeur a accepté l''offre de 910.0 MAD.', 910, '2026-06-13 11:49:57.297631', NULL, false);
INSERT INTO public.messages_negociation VALUES ('781fb6c5-7e52-4800-8e03-5a79d3089861', 'e453485e-1b5a-43dc-a06c-fafce4afe5e0', 'SYSTEM', '🎉 🎉 Accord trouvé automatiquement ! Prix final : 910.00 MAD.', 910, '2026-06-13 11:50:04.414', NULL, false);
INSERT INTO public.messages_negociation VALUES ('c6b50d7a-614b-497c-acf6-d2709235ba1a', 'f2373e44-b6a7-4a61-9152-168d69dd8088', 'SYSTEM', 'La négociation a commencé.', 1099, '2026-06-13 11:54:57.99717', '2026-06-13 11:55:02.322282', true);
INSERT INTO public.messages_negociation VALUES ('3c963271-3043-4ae4-8651-5eb116b334b2', 'bc6cf121-17ac-445b-9343-d547e3a48d6e', 'SYSTEM', 'La négociation a commencé.', 759.39, '2026-05-19 15:22:10.542991', '2026-05-19 15:22:12.589933', true);
INSERT INTO public.messages_negociation VALUES ('c95b1256-9e09-4008-8dac-cb527742fac8', 'bc6cf121-17ac-445b-9343-d547e3a48d6e', 'SYSTEM', '🤖 L''acheteur a lancé une négociation automatique avec un budget de 1000 MAD.', 0, '2026-05-19 15:22:18.265772', '2026-05-19 15:22:18.332046', true);
INSERT INTO public.messages_negociation VALUES ('965c54e3-0e85-4c77-a3fc-f0a790d1a547', 'f2373e44-b6a7-4a61-9152-168d69dd8088', 'VENDEUR', 'Le prix actuel du produit est 1099 MAD au lieu de 1199. Quel prix souhaitez-vous proposer ?', 1099, '2026-06-13 11:54:58.071554', '2026-06-13 11:55:02.334616', true);
INSERT INTO public.messages_negociation VALUES ('a549de6f-6813-4c2e-85e3-e41de76b144c', 'f2373e44-b6a7-4a61-9152-168d69dd8088', 'ACHETEUR', 'Je propose un prix de 900 MAD', 900, '2026-06-13 11:55:30.885593', NULL, false);
INSERT INTO public.messages_negociation VALUES ('3a5620eb-99f1-494a-b585-746388c344b5', 'f2373e44-b6a7-4a61-9152-168d69dd8088', 'VENDEUR', 'Le vendeur propose 1040.00 MAD.', 1040, '2026-06-13 11:55:33.99', '2026-06-13 11:56:35.40708', true);
INSERT INTO public.messages_negociation VALUES ('21dbe5e2-6130-4381-88e5-69bcd03d0891', '356d9753-4e33-4cff-bb02-139b7d3a2a51', 'SYSTEM', '🤖 L''acheteur a lancé une négociation automatique avec un budget de 1200 MAD.', 0, '2026-06-13 11:57:39.116583', '2026-06-13 11:57:39.379867', true);
INSERT INTO public.messages_negociation VALUES ('1c34178f-fdb6-4651-a2e3-69b04fde2159', '356d9753-4e33-4cff-bb02-139b7d3a2a51', 'SYSTEM', '🎉 Le vendeur a accepté l''offre de 1130.0 MAD.', 1130, '2026-06-13 11:57:39.464337', NULL, false);
INSERT INTO public.messages_negociation VALUES ('0b116bda-ba6c-4aaa-a087-5f2e1600df85', '356d9753-4e33-4cff-bb02-139b7d3a2a51', 'SYSTEM', '🎉 🎉 Accord trouvé automatiquement ! Prix final : 1130.00 MAD.', 1130, '2026-06-13 11:57:45.179', NULL, false);


--
-- Data for Name: negociations; Type: TABLE DATA; Schema: public; Owner: postgres
--

INSERT INTO public.negociations VALUES ('356d9753-4e33-4cff-bb02-139b7d3a2a51', 'a0000000-0000-0000-0000-000000000003', NULL, 1130, 0, '34ad15ff-274f-5973-af74-512bc58f037a', 1399, 'ACCEPTED', 'a0000000-0000-0000-0000-000000000002', '2026-06-13 11:48:30.3869', '2026-06-13 11:48:30.3869', '2026-06-13 11:48:30.09463', 'AUTO');
INSERT INTO public.negociations VALUES ('bc6cf121-17ac-445b-9343-d547e3a48d6e', 'a0000000-0000-0000-0000-000000000003', NULL, 650, 0, '1f7de7e2-25b5-4f38-952b-896c7d94b7c6', 759.39, 'ACCEPTED', 'a0000000-0000-0000-0000-000000000002', '2026-05-19 15:22:10.540567', '2026-05-19 15:22:10.540567', '2026-05-19 15:22:10.538322', 'AUTO');
INSERT INTO public.negociations VALUES ('757aa5b6-5ae1-4861-9444-edaaba87e2ce', 'a0000000-0000-0000-0000-000000000003', NULL, 520, 0, '1f7de7e2-25b5-4f38-952b-896c7d94b7c6', 759.39, 'ACCEPTED', 'a0000000-0000-0000-0000-000000000002', '2026-06-12 21:49:57.518046', '2026-06-12 21:49:57.518046', '2026-06-12 21:49:57.448881', 'AUTO');
INSERT INTO public.negociations VALUES ('613801c7-c0ba-4cdc-af51-c58c3237b5c9', 'a0000000-0000-0000-0000-000000000003', NULL, 1199, 0, '3bb56670-aaa5-564b-94b9-e582ecf8f319', 1199, 'CLOSED', 'a0000000-0000-0000-0000-000000000002', '2026-06-13 10:35:57.894834', '2026-06-13 10:35:57.894834', '2026-06-13 10:35:57.889647', 'AUTO');
INSERT INTO public.negociations VALUES ('dcdb9815-95a2-4232-a0a4-4a34d92f3c6b', 'a0000000-0000-0000-0000-000000000003', NULL, 1000, 0, '3bb56670-aaa5-564b-94b9-e582ecf8f319', 1199, 'ACCEPTED', 'a0000000-0000-0000-0000-000000000002', '2026-06-13 10:36:35.140505', '2026-06-13 10:36:35.140505', '2026-06-13 10:36:35.134401', 'AUTO');
INSERT INTO public.negociations VALUES ('e453485e-1b5a-43dc-a06c-fafce4afe5e0', 'a0000000-0000-0000-0000-000000000002', NULL, 910, 0, '3bb56670-aaa5-564b-94b9-e582ecf8f319', 1099, 'ACCEPTED', 'a0000000-0000-0000-0000-000000000002', '2026-06-13 11:49:31.561224', '2026-06-13 11:49:31.561224', '2026-06-13 11:49:31.543403', 'AUTO');
INSERT INTO public.negociations VALUES ('f2373e44-b6a7-4a61-9152-168d69dd8088', 'a0000000-0000-0000-0000-000000000003', NULL, 1040, 1, '3bb56670-aaa5-564b-94b9-e582ecf8f319', 1099, 'OPEN', 'a0000000-0000-0000-0000-000000000002', '2026-06-13 11:54:57.989193', '2026-06-13 11:54:57.989193', '2026-06-13 11:54:57.979836', 'MANUAL');


--
-- Name: messages_negociation messages_negociation_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.messages_negociation
    ADD CONSTRAINT messages_negociation_pkey PRIMARY KEY (id);


--
-- Name: negociations negociations_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.negociations
    ADD CONSTRAINT negociations_pkey PRIMARY KEY (id);


--
-- Name: idx_nego_buyer_prod; Type: INDEX; Schema: public; Owner: postgres
--

CREATE UNIQUE INDEX idx_nego_buyer_prod ON public.negociations USING btree (acheteur_id, produit_id) WHERE ((status)::text = 'OPEN'::text);


--
-- Name: idx_nego_vendeur_date; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX idx_nego_vendeur_date ON public.negociations USING btree (vendeur_id, date_update DESC);


--
-- PostgreSQL database dump complete
--

\unrestrict e5Z6lLXpFZ7NXuEueDICZOJlt0H2jo3lOb2QjmjYvDSqcdcppAQpH2sDByx3ENl

