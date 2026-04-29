def create_database(connection):
    with connection:
        connection.executescript(
        """

        -- ===========
        -- ===========
        --   PRAGMAS
        -- ===========
        -- ===========

        PRAGMA encoding = 'UTF-8';
        PRAGMA journal_mode = WAL;
        PRAGMA auto_vacuum = INCREMENTAL;
        PRAGMA user_version = 0;

        -- =======================
        -- =======================
        --   TABLES AND TRIGGERS
        -- =======================
        -- =======================

        -- TABLES CREATION ORDER:
        -- Users
        -- UserGenInfo
        -- Workouts
        -- Exercises
        -- ExercisesMetrics
        -- WorkoutSessions
        -- SessionValues
        -- WorkoutItems
        -- ExercisesXMetrics
        -- Perimeters
        -- PerimetersRecords
        -- Skinfolds
        -- Protocols
        -- SkinfoldRecords
        -- BodyFatPercentage
        -- BodyMass
        -- SkinfoldsXProtocols

        -- =======
        --  Users
        -- =======
        
        CREATE TABLE IF NOT EXISTS  Users(
        
        id INTEGER PRIMARY KEY,

        first_name TEXT NOT NULL CHECK (length(first_name) > 0),
        last_name TEXT DEFAULT NULL,
        email TEXT NOT NULL COLLATE NOCASE UNIQUE CHECK (length(email) > 0),
        password TEXT NOT NULL CHECK (length(password) > 0),

        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )STRICT;

        -- Trigger to update the 'updated_at' field
        CREATE TRIGGER IF NOT EXISTS trg_users_updated_at
        AFTER UPDATE ON Users
        FOR EACH ROW
        WHEN OLD.updated_at IS NEW.updated_at
        BEGIN
            UPDATE Users SET updated_at = CURRENT_TIMESTAMP WHERE id = OLD.id;
        END;

        -- =============
        --  UserGenInfo
        -- =============
        
        CREATE TABLE IF NOT EXISTS UserGenInfo(
        
        id INTEGER PRIMARY KEY,
        user_id INTEGER UNIQUE NOT NULL,

        gender INTEGER NOT NULL CHECK(gender IN (0,1)), -- 0 = male 1 = female
        height REAL NOT NULL CHECK(height BETWEEN 0.0 AND 250),
        birth_date TEXT NOT NULL CHECK(birth_date IS strftime('%Y-%m-%d', birth_date)),

        CONSTRAINT ugi_user_fk FOREIGN KEY (user_id)
          REFERENCES Users(id) ON DELETE CASCADE
        )STRICT;

        -- ==========
        --  Workouts
        -- ==========
        
        -- Creates the Workout table between
        -- WorkoutSessions and WorkoutItems
        CREATE TABLE IF NOT EXISTS Workouts(
        
        id INTEGER PRIMARY KEY,
        user_id INTEGER, -- Should only be NULL for system workouts

        name TEXT NOT NULL CHECK (length(name) > 0),
        type TEXT,
        notes TEXT,

        is_system INTEGER NOT NULL DEFAULT 0 CHECK (is_system IN (0, 1)),
        is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
        deleted_at TEXT CHECK((deleted_at IS NULL) OR
            (deleted_at IS strftime('%Y-%m-%d %H:%M:%S', deleted_at))),

        CONSTRAINT system_logic CHECK(
            (is_system = 1 AND user_id IS NULL) OR
            (is_system = 0 AND user_id IS NOT NULL)),
        CONSTRAINT active_logic CHECK(
            (is_active = 1 AND deleted_at IS NULL) OR
            (is_active = 0 AND deleted_at IS NOT NULL)),
        CONSTRAINT unique_workout UNIQUE (user_id, name) ON CONFLICT ABORT,
        CONSTRAINT wo_user_fk FOREIGN KEY (user_id)
            REFERENCES Users(id) ON DELETE CASCADE
        )STRICT;

        -- ===========
        --  Exercises
        -- ===========
        
        CREATE TABLE IF NOT EXISTS Exercises(
        
        id INTEGER PRIMARY KEY,
        user_id INTEGER, -- Should only be NULL for system exercises
        
        name TEXT NOT NULL CHECK (length(name) > 0),
        description TEXT,

        is_system INTEGER NOT NULL DEFAULT 0 CHECK (is_system IN (0, 1)),
        is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
        deleted_at TEXT CHECK((deleted_at IS NULL) OR
            (deleted_at IS strftime('%Y-%m-%d %H:%M:%S', deleted_at))),

        CONSTRAINT system_logic CHECK(
            (is_system = 1 AND user_id IS NULL) OR
            (is_system = 0 AND user_id IS NOT NULL)),
        CONSTRAINT active_logic CHECK(
            (is_active = 1 AND deleted_at IS NULL) OR
            (is_active = 0 AND deleted_at IS NOT NULL)),       
        CONSTRAINT unique_exercise UNIQUE (user_id, name) ON CONFLICT ABORT,
        CONSTRAINT ex_user_fk FOREIGN KEY (user_id)
            REFERENCES Users(id) ON DELETE CASCADE
        )STRICT;

        -- =================
        --  ExercisesMetrics
        -- =================
        
        CREATE TABLE IF NOT EXISTS ExercisesMetrics(
        
        id INTEGER PRIMARY KEY,
        user_id INTEGER, -- Should only be NULL for system metrics

        metric TEXT NOT NULL CHECK (length(metric) > 0),
        unit TEXT NOT NULL CHECK (length(unit) > 0),
        description TEXT,

        is_system INTEGER NOT NULL DEFAULT 0 CHECK (is_system IN (0, 1)),
        is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
        deleted_at TEXT CHECK((deleted_at IS NULL) OR
            (deleted_at IS strftime('%Y-%m-%d %H:%M:%S', deleted_at))),

        CONSTRAINT system_logic CHECK(
            (is_system = 1 AND user_id IS NULL) OR
            (is_system = 0 AND user_id IS NOT NULL)),
        CONSTRAINT active_logic CHECK(
            (is_active = 1 AND deleted_at IS NULL) OR
            (is_active = 0 AND deleted_at IS NOT NULL)),
        CONSTRAINT unique_metric UNIQUE (user_id, metric, unit) ON CONFLICT ABORT,
        CONSTRAINT met_user_fk FOREIGN KEY (user_id)
            REFERENCES Users(id) ON DELETE CASCADE
        )STRICT;

        -- =================
        --  WorkoutSessions
        -- =================
        
        CREATE TABLE IF NOT EXISTS WorkoutSessions(
        
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL,
        workout_id INTEGER,

        date TEXT NOT NULL CHECK(date IS strftime('%Y-%m-%d', date)),
        start_time TEXT NOT NULL CHECK(
            start_time IS strftime('%Y-%m-%d %H:%M:%S', start_time)),
        end_time TEXT NOT NULL CHECK(
            end_time IS strftime('%Y-%m-%d %H:%M:%S', end_time)),
        
        notes TEXT,

        CONSTRAINT time_logic CHECK(start_time < end_time AND date(start_time) IS date),
        CONSTRAINT wos_user_fk FOREIGN KEY (user_id)
            REFERENCES Users(id) ON DELETE CASCADE,
        CONSTRAINT wos_workout_fk FOREIGN KEY (workout_id)
            REFERENCES Workouts(id) ON DELETE SET NULL
        )STRICT;

        -- ===============
        --  SessionValues
        -- ===============

        CREATE TABLE IF NOT EXISTS SessionValues(
        
        id INTEGER PRIMARY KEY,
        session_id INTEGER NOT NULL,
        exercise_id INTEGER NOT NULL,
        metric_id INTEGER NOT NULL ,

        recorded_value REAL NOT NULL CHECK(recorded_value >= 0),
        set_number INTEGER NOT NULL CHECK(set_number >= 0),

        CONSTRAINT unique_value_entry
          UNIQUE (session_id, exercise_id, set_number, metric_id) ON CONFLICT ABORT,
        CONSTRAINT ssv_session_fk FOREIGN KEY (session_id)
            REFERENCES WorkoutSessions(id) ON DELETE CASCADE,
        CONSTRAINT ssv_exercise_fk FOREIGN KEY (exercise_id)
            REFERENCES Exercises(id) ON DELETE RESTRICT,
        CONSTRAINT ssv_metric_fk FOREIGN KEY (metric_id)
            REFERENCES ExercisesMetrics(id) ON DELETE RESTRICT
        )STRICT;

        -- ==============
        --  WorkoutItems
        -- ==============

        CREATE TABLE IF NOT EXISTS WorkoutItems(

        id INTEGER PRIMARY KEY,
        workout_id INTEGER NOT NULL,
        exercise_id INTEGER NOT NULL,

        sets INTEGER NOT NULL CHECK(sets > 0),
        reps INTEGER NOT NULL CHECK(reps > 0),
        order_index INTEGER NOT NULL CHECK(order_index > 0),

        CONSTRAINT woi_workout_fk FOREIGN KEY (workout_id)
            REFERENCES Workouts(id) ON DELETE CASCADE,
        CONSTRAINT woi_exercise_fk FOREIGN KEY (exercise_id)
            REFERENCES Exercises(id) ON DELETE RESTRICT
        )STRICT;

        -- ===================
        --  ExercisesXMetrics
        -- ===================
        
        CREATE TABLE IF NOT EXISTS ExercisesXMetrics(

        exercise_id INTEGER NOT NULL,
        metric_id INTEGER NOT NULL,

        PRIMARY KEY (exercise_id, metric_id),
        CONSTRAINT exm_exercise_fk FOREIGN KEY (exercise_id)
            REFERENCES Exercises(id) ON DELETE CASCADE,
        CONSTRAINT exm_metrics_fk FOREIGN KEY (metric_id)
            REFERENCES ExercisesMetrics(id) ON DELETE CASCADE
        )STRICT;
        
        -- ============
        --  Perimeters
        -- ============

        CREATE TABLE IF NOT EXISTS Perimeters(
        
        id INTEGER PRIMARY KEY,
        user_id INTEGER, -- Should only be NULL for system perimeters
        
        perimeter TEXT NOT NULL CHECK(length(perimeter) > 0),
        description TEXT,

        is_system INTEGER NOT NULL DEFAULT 0 CHECK (is_system IN (0, 1)),
        is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
        deleted_at TEXT CHECK((deleted_at IS NULL) OR
            (deleted_at IS strftime('%Y-%m-%d %H:%M:%S', deleted_at))),

        CONSTRAINT system_logic CHECK(
            (is_system = 1 AND user_id IS NULL) OR
            (is_system = 0 AND user_id IS NOT NULL)),
        CONSTRAINT active_logic CHECK(
            (is_active = 1 AND deleted_at IS NULL) OR
            (is_active = 0 AND deleted_at IS NOT NULL)),
        CONSTRAINT unique_perimeter UNIQUE (user_id, perimeter),
        CONSTRAINT prm_user_fk FOREIGN KEY (user_id)
            REFERENCES Users(id) ON DELETE CASCADE
        )STRICT;

        -- ===================
        --  PerimetersRecords
        -- ===================

        CREATE TABLE IF NOT EXISTS PerimetersRecords(
        
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL,
        perimeter_id INTEGER NOT NULL,

        value REAL NOT NULL CHECK(value > 0),
        date TEXT NOT NULL CHECK(date IS strftime('%Y-%m-%d', date)),
        note TEXT,

        CONSTRAINT prec_user_fk FOREIGN KEY (user_id)
            REFERENCES Users(id) ON DELETE CASCADE,
        CONSTRAINT prec_perimeter_fk FOREIGN KEY (perimeter_id)
            REFERENCES Perimeters(id) ON DELETE CASCADE
        )STRICT;

        -- ===========
        --  Skinfolds
        -- ===========

        CREATE TABLE IF NOT EXISTS Skinfolds(
        
        id INTEGER PRIMARY KEY,
        user_id INTEGER, -- Should only be NULL for system skinfolds

        skinfold TEXT NOT NULL CHECK(length(skinfold) > 0),
        description TEXT,

        is_system INTEGER NOT NULL DEFAULT 0 CHECK (is_system IN (0, 1)),
        is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
        deleted_at TEXT CHECK((deleted_at IS NULL) OR
            (deleted_at IS strftime('%Y-%m-%d %H:%M:%S', deleted_at))),        

        CONSTRAINT system_logic CHECK(
            (is_system = 1 AND user_id IS NULL) OR
            (is_system = 0 AND user_id IS NOT NULL)),
        CONSTRAINT active_logic CHECK(
            (is_active = 1 AND deleted_at IS NULL) OR
            (is_active = 0 AND deleted_at IS NOT NULL)),
        CONSTRAINT unique_skinfold UNIQUE (user_id, skinfold),
        CONSTRAINT skf_user_fk FOREIGN KEY (user_id)
            REFERENCES Users(id) ON DELETE CASCADE
        )STRICT;

        -- ===========
        --  Protocols
        -- ===========

        CREATE TABLE IF NOT EXISTS Protocols(
        
        id INTEGER PRIMARY KEY,
        user_id INTEGER, -- Should only be NULL for system protocols

        protocol TEXT NOT NULL CHECK(length(protocol) > 0),

        is_system INTEGER NOT NULL DEFAULT 0 CHECK (is_system IN (0, 1)),
        is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
        deleted_at TEXT CHECK((deleted_at IS NULL) OR
            (deleted_at IS strftime('%Y-%m-%d %H:%M:%S', deleted_at))),

        CONSTRAINT system_logic CHECK(
            (is_system = 1 AND user_id IS NULL) OR
            (is_system = 0 AND user_id IS NOT NULL)),
        CONSTRAINT active_logic CHECK(
            (is_active = 1 AND deleted_at IS NULL) OR
            (is_active = 0 AND deleted_at IS NOT NULL)),
        CONSTRAINT unique_protocol UNIQUE (user_id, protocol),
        CONSTRAINT pt_user_fk FOREIGN KEY (user_id)
            REFERENCES Users(id) ON DELETE CASCADE
        )STRICT;

        -- =================
        --  SkinfoldRecords
        -- =================

        CREATE TABLE IF NOT EXISTS SkinfoldRecords(
        
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL,
        skinfold_id INTEGER NOT NULL,
        protocol_id INTEGER,
        
        date TEXT NOT NULL CHECK(date IS strftime('%Y-%m-%d', date)),
        value REAL NOT NULL CHECK(value > 0 AND value < 300),
        note TEXT,

        CONSTRAINT sfr_user_fk FOREIGN KEY (user_id)
            REFERENCES Users(id) ON DELETE CASCADE,
        CONSTRAINT sfr_skinfold_fk FOREIGN KEY (skinfold_id)
            REFERENCES Skinfolds(id) ON DELETE RESTRICT,
        CONSTRAINT sfr_protocol_fk FOREIGN KEY (protocol_id)
            REFERENCES Protocols(id) ON DELETE RESTRICT
        )STRICT;

        -- ===================
        --  BodyFatPercentage
        -- ===================

        CREATE TABLE IF NOT EXISTS BodyFatPercentage(
        
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL,

        date TEXT NOT NULL CHECK(date IS strftime('%Y-%m-%d', date)),
        value REAL NOT NULL CHECK(value > 0 AND value < 1),
        source INTEGER NOT NULL CHECK(source IN (1,2,3)), 
        -- 1 is skinfold, 2 is bioimpedance, 3 is other

        CONSTRAINT bfp_user_fk FOREIGN KEY (user_id)
            REFERENCES Users(id) ON DELETE CASCADE
        )STRICT;

        -- ==========
        --  BodyMass
        -- ==========

        CREATE TABLE IF NOT EXISTS BodyMass(
        
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL,

        date TEXT NOT NULL CHECK(date IS strftime('%Y-%m-%d', date)),
        mass REAL NOT NULL CHECK(mass > 0 AND mass < 350),
        note TEXT,

        CONSTRAINT bm_user_fk FOREIGN KEY (user_id)
            REFERENCES Users(id) ON DELETE CASCADE
        )STRICT;

        -- =====================
        --  SkinfoldsXProtocols
        -- =====================

        CREATE TABLE IF NOT EXISTS SkinfoldsXProtocols(
        
        skinfold_id INTEGER NOT NULL,
        protocol_id INTEGER NOT NULL,

        PRIMARY KEY (skinfold_id, protocol_id),
        CONSTRAINT sfp_skinfold_fk FOREIGN KEY (skinfold_id)
            REFERENCES Skinfolds(id) ON DELETE CASCADE,
        CONSTRAINT sfp_protocol_fk FOREIGN KEY (protocol_id)
            REFERENCES Protocols(id) ON DELETE CASCADE
        )STRICT;

        -- ===========
        -- ===========
        --   INDEXES
        -- ===========
        -- ===========

        -- ======================
        --  FOREIGN KEYS INDEXES
        -- ======================

        -- WorkoutSessions
        CREATE INDEX IF NOT EXISTS workoutsessions_users_fk
        ON WorkoutSessions(
        user_id);

        CREATE INDEX IF NOT EXISTS workoutsessions_workouts_fk
        ON WorkoutSessions(
        workout_id);

        -- SesionValues
        CREATE INDEX IF NOT EXISTS sessionvalues_exercises_fk
        ON SessionValues(
        exercise_id);

        CREATE INDEX IF NOT EXISTS sessionvalues_metrics_fk
        ON SessionValues(
        metric_id);

        -- WorkoutItems
        CREATE INDEX IF NOT EXISTS workoutitems_workouts_fk
        ON WorkoutItems(
        workout_id);

        CREATE INDEX IF NOT EXISTS workoutitems_exercises_fk
        ON WorkoutItems(
        exercise_id);

        -- PerimetersRecords
        CREATE INDEX IF NOT EXISTS perimetersrecords_users_fk
        ON PerimetersRecords(
        user_id);

        CREATE INDEX IF NOT EXISTS perimetersrecords_perimeters_fk
        ON PerimetersRecords(
        perimeter_id);

        -- SkinfoldRecords
        CREATE INDEX IF NOT EXISTS skinfoldrecords_users_fk
        ON SkinfoldRecords(
        user_id);

        CREATE INDEX IF NOT EXISTS skinfoldrecords_skinfolds_fk
        ON SkinfoldRecords(
        skinfold_id);

        CREATE INDEX IF NOT EXISTS skinfoldrecords_protocols_fk
        ON SkinfoldRecords(
        protocol_id);

        -- BodyFatPercentage
        CREATE INDEX IF NOT EXISTS bodyfatpercentage_users_fk
        ON BodyFatPercentage(
        user_id
        );

        --BodyMass
        CREATE INDEX IF NOT EXISTS bodymass_users_fk
        ON BodyMass(
        user_id
        );

        -- =================
        --  REVERSE INDEXES
        -- =================

        -- Used for connection tables (ExercisesXMetrics, SkinfoldsXProtocols)

        CREATE INDEX IF NOT EXISTS reverse_exercisesxmetrics
        ON ExercisesXMetrics(
        metric_id, exercise_id
        );

        CREATE INDEX IF NOT EXISTS reverse_skinfoldsxprotocols
        ON SkinfoldsXProtocols(
        protocol_id, skinfold_id
        );
        """
    )