CREATE TABLE IF NOT EXISTS public."user"
(
    id integer NOT NULL DEFAULT nextval('user_id_seq'::regclass),
    username character varying(50) COLLATE pg_catalog."default" NOT NULL,
    email character varying(100) COLLATE pg_catalog."default" NOT NULL,
    password character varying(150) COLLATE pg_catalog."default" NOT NULL,
    role character varying(20) COLLATE pg_catalog."default" NOT NULL,
    created_at timestamp without time zone,
    full_name character varying(200) COLLATE pg_catalog."default",
    group_number character varying(20) COLLATE pg_catalog."default",
    CONSTRAINT user_pkey PRIMARY KEY (id),
    CONSTRAINT user_email_key UNIQUE (email),
    CONSTRAINT user_username_key UNIQUE (username)
)

TABLESPACE pg_default;











CREATE TABLE IF NOT EXISTS public.topic
(
    id integer NOT NULL DEFAULT nextval('topic_id_seq'::regclass),
    title character varying(200) COLLATE pg_catalog."default" NOT NULL,
    description text COLLATE pg_catalog."default",
    created_at timestamp without time zone,
    teacher_id integer NOT NULL,
    CONSTRAINT topic_pkey PRIMARY KEY (id),
    CONSTRAINT topic_teacher_id_fkey FOREIGN KEY (teacher_id)
        REFERENCES public."user" (id) MATCH SIMPLE
        ON UPDATE NO ACTION
        ON DELETE NO ACTION
)

TABLESPACE pg_default;







CREATE TABLE IF NOT EXISTS public.student_topics
(
    id integer NOT NULL DEFAULT nextval('student_topics_id_seq'::regclass),
    student_id integer NOT NULL,
    topic_id integer NOT NULL,
    assigned_at timestamp without time zone,
    CONSTRAINT student_topics_pkey PRIMARY KEY (id),
    CONSTRAINT unique_student_assignment UNIQUE (student_id),
    CONSTRAINT student_topics_student_id_fkey FOREIGN KEY (student_id)
        REFERENCES public."user" (id) MATCH SIMPLE
        ON UPDATE NO ACTION
        ON DELETE NO ACTION,
    CONSTRAINT student_topics_topic_id_fkey FOREIGN KEY (topic_id)
        REFERENCES public.topic (id) MATCH SIMPLE
        ON UPDATE NO ACTION
        ON DELETE NO ACTION
)

TABLESPACE pg_default;




