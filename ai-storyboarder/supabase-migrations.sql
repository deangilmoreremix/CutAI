-- AI Storyboarder Database Schema for Supabase
-- Run these migrations in Supabase SQL Editor

-- Projects table
CREATE TABLE projects (
  id SERIAL PRIMARY KEY,
  title VARCHAR(255) NOT NULL,
  genre VARCHAR(100),
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Scripts table
CREATE TABLE scripts (
  id SERIAL PRIMARY KEY,
  project_id INTEGER REFERENCES projects(id) ON DELETE CASCADE,
  title VARCHAR(255),
  genre VARCHAR(100),
  logline TEXT,
  content TEXT,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Scenes table
CREATE TABLE scenes (
  id SERIAL PRIMARY KEY,
  script_id INTEGER REFERENCES scripts(id) ON DELETE CASCADE,
  scene_number INTEGER NOT NULL,
  title VARCHAR(255),
  location VARCHAR(255),
  time_of_day VARCHAR(50),
  description TEXT,
  characters TEXT[], -- PostgreSQL array
  mood JSONB, -- Store mood scores as JSON
  soundtrack JSONB, -- Store soundtrack info as JSON
  order_position INTEGER,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Shots table
CREATE TABLE shots (
  id SERIAL PRIMARY KEY,
  scene_id INTEGER REFERENCES scenes(id) ON DELETE CASCADE,
  shot_number INTEGER NOT NULL,
  shot_type VARCHAR(50),
  camera_angle VARCHAR(50),
  camera_movement VARCHAR(100),
  description TEXT,
  duration_seconds INTEGER,
  sd_prompt TEXT,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX idx_scenes_script_id ON scenes(script_id);
CREATE INDEX idx_scenes_order_position ON scenes(order_position);
CREATE INDEX idx_shots_scene_id ON shots(scene_id);
CREATE INDEX idx_scripts_project_id ON scripts(project_id);

-- Row Level Security (RLS) - enable if needed
-- ALTER TABLE projects ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE scripts ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE scenes ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE shots ENABLE ROW LEVEL SECURITY;