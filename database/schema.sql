-- ==============================================================================
-- AI-Powered Integrated Smart Monitoring System for Aquaculture, Poultry & Mushroom Farming
-- Database Schema Definition (database/schema.sql)
-- Target RDBMS: MySQL 8.0+ (InnoDB Engine, utf8mb4)
-- ==============================================================================

-- 1. Create Database if not exists
CREATE DATABASE IF NOT EXISTS `smart_farming_db`
    DEFAULT CHARACTER SET utf8mb4
    DEFAULT COLLATE utf8mb4_unicode_ci;

USE `smart_farming_db`;

-- Drop existing tables in dependency order if recreating (commented out for safety)
-- SET FOREIGN_KEY_CHECKS = 0;
-- DROP TABLE IF EXISTS alert_notifications, alert_thresholds, weather_logs, telemetry_readings, sensor_devices, farm_units, species_growth_stages, species, domains;
-- SET FOREIGN_KEY_CHECKS = 1;

-- ------------------------------------------------------------------------------
-- Table 1: domains
-- High-level farming domain categories
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `domains` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `code` VARCHAR(32) NOT NULL UNIQUE,
    `name` VARCHAR(100) NOT NULL,
    `description` TEXT NULL,
    `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- Table 2: species
-- Registered farming species (12 core categories + extensible custom species)
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `species` (
    `id` VARCHAR(64) PRIMARY KEY,
    `domain_id` INT NOT NULL,
    `common_name` VARCHAR(100) NOT NULL,
    `scientific_name` VARCHAR(150) NULL,
    `primary_purpose` VARCHAR(100) NOT NULL,
    `is_core_species` BOOLEAN NOT NULL DEFAULT TRUE,
    `provenance_note` TEXT NULL,
    `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT `fk_species_domain` FOREIGN KEY (`domain_id`)
        REFERENCES `domains` (`id`) ON DELETE RESTRICT,
    INDEX `idx_species_domain` (`domain_id`),
    INDEX `idx_species_core` (`is_core_species`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- Table 3: species_growth_stages
-- Documented biological lifecycle stages and empirical baseline setpoints
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `species_growth_stages` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `species_id` VARCHAR(64) NOT NULL,
    `stage_code` VARCHAR(64) NOT NULL,
    `stage_name` VARCHAR(100) NOT NULL,
    `stage_order` INT NOT NULL DEFAULT 1,
    `duration_days_min` INT NULL,
    `duration_days_max` INT NULL,
    `temp_min_c` DECIMAL(5, 2) NULL,
    `temp_optimal_c` DECIMAL(5, 2) NULL,
    `temp_max_c` DECIMAL(5, 2) NULL,
    `humidity_or_do_min` DECIMAL(6, 2) NULL,
    `humidity_or_do_optimal` DECIMAL(6, 2) NULL,
    `humidity_or_do_max` DECIMAL(6, 2) NULL,
    `reference_provenance` VARCHAR(255) NOT NULL,
    `notes` TEXT NULL,
    `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_stage_species` FOREIGN KEY (`species_id`)
        REFERENCES `species` (`id`) ON DELETE CASCADE,
    UNIQUE KEY `uq_species_stage` (`species_id`, `stage_code`),
    INDEX `idx_stage_species_order` (`species_id`, `stage_order`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- Table 4: farm_units
-- Monitored operational assets (e.g. pond, poultry house, mushroom grow tunnel)
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `farm_units` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `domain_id` INT NOT NULL,
    `current_species_id` VARCHAR(64) NULL,
    `current_stage_id` INT NULL,
    `unit_identifier` VARCHAR(64) NOT NULL UNIQUE,
    `name` VARCHAR(100) NOT NULL,
    `unit_type` VARCHAR(64) NOT NULL,
    `capacity_volume` DECIMAL(12, 2) NULL,
    `capacity_unit` VARCHAR(24) NULL,
    `current_stock_count` INT NULL,
    `cycle_start_date` DATE NULL,
    `latitude` DECIMAL(9, 6) NULL,
    `longitude` DECIMAL(9, 6) NULL,
    `location_name` VARCHAR(150) NULL,
    `is_active` BOOLEAN NOT NULL DEFAULT TRUE,
    `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT `fk_farm_domain` FOREIGN KEY (`domain_id`)
        REFERENCES `domains` (`id`) ON DELETE RESTRICT,
    CONSTRAINT `fk_farm_species` FOREIGN KEY (`current_species_id`)
        REFERENCES `species` (`id`) ON DELETE SET NULL,
    CONSTRAINT `fk_farm_stage` FOREIGN KEY (`current_stage_id`)
        REFERENCES `species_growth_stages` (`id`) ON DELETE SET NULL,
    INDEX `idx_farm_domain` (`domain_id`),
    INDEX `idx_farm_active` (`is_active`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- Table 5: sensor_devices
-- Physical hardware microcontrollers (ESP32) and telemetry edge nodes
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `sensor_devices` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `device_uuid` VARCHAR(64) NOT NULL UNIQUE,
    `farm_unit_id` INT NULL,
    `hardware_model` VARCHAR(100) NOT NULL DEFAULT 'ESP32-DevKitV1',
    `mac_address` VARCHAR(32) NULL,
    `firmware_version` VARCHAR(32) NOT NULL DEFAULT '1.0.0',
    `ip_address` VARCHAR(45) NULL,
    `status` ENUM('online', 'offline', 'error', 'maintenance') NOT NULL DEFAULT 'offline',
    `last_heartbeat_at` TIMESTAMP NULL,
    `is_active` BOOLEAN NOT NULL DEFAULT TRUE,
    `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT `fk_device_farm_unit` FOREIGN KEY (`farm_unit_id`)
        REFERENCES `farm_units` (`id`) ON DELETE SET NULL,
    INDEX `idx_device_unit` (`farm_unit_id`),
    INDEX `idx_device_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- Table 6: telemetry_readings
-- Unified, maintainable time-series parameter readings
-- Avoids adding table columns for every new sensor parameter.
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `telemetry_readings` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `farm_unit_id` INT NOT NULL,
    `species_id` VARCHAR(64) NOT NULL,
    `recorded_at` TIMESTAMP NOT NULL,
    `parameter_id` VARCHAR(64) NOT NULL,
    `numeric_value` DECIMAL(12, 4) NOT NULL,
    `unit` VARCHAR(32) NOT NULL,
    `source_type` ENUM('hardware', 'simulation', 'dataset_import', 'manual') NOT NULL,
    `is_simulated` BOOLEAN NOT NULL DEFAULT FALSE,
    `device_id` INT NULL,
    `data_quality` ENUM('good', 'suspect', 'calibrating', 'error') NOT NULL DEFAULT 'good',
    `source_dataset_ref` VARCHAR(255) NULL,
    `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_telemetry_farm_unit` FOREIGN KEY (`farm_unit_id`)
        REFERENCES `farm_units` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_telemetry_species` FOREIGN KEY (`species_id`)
        REFERENCES `species` (`id`) ON DELETE RESTRICT,
    CONSTRAINT `fk_telemetry_device` FOREIGN KEY (`device_id`)
        REFERENCES `sensor_devices` (`id`) ON DELETE SET NULL,
    INDEX `idx_telemetry_unit_time` (`farm_unit_id`, `recorded_at`),
    INDEX `idx_telemetry_param_time` (`parameter_id`, `recorded_at`),
    INDEX `idx_telemetry_species_param` (`species_id`, `parameter_id`, `recorded_at`),
    INDEX `idx_telemetry_sim` (`is_simulated`),
    INDEX `idx_telemetry_source` (`source_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- Table 7: weather_logs
-- Meteorological intelligence observations and short-term forecast records
-- Explicitly segregated from indoor/water measurements.
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `weather_logs` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `farm_unit_id` INT NULL,
    `recorded_at` TIMESTAMP NOT NULL,
    `source_provider` VARCHAR(64) NOT NULL DEFAULT 'mock_weather_service',
    `is_mock` BOOLEAN NOT NULL DEFAULT TRUE,
    `ambient_temperature_c` DECIMAL(5, 2) NOT NULL,
    `relative_humidity_pct` DECIMAL(5, 2) NOT NULL,
    `atmospheric_pressure_hpa` DECIMAL(7, 2) NULL,
    `precipitation_rate_mm_h` DECIMAL(6, 2) NOT NULL DEFAULT 0.00,
    `wind_speed_m_s` DECIMAL(5, 2) NULL,
    `wind_direction_deg` INT NULL,
    `solar_radiation_w_m2` DECIMAL(7, 2) NULL,
    `weather_condition` VARCHAR(64) NOT NULL DEFAULT 'Clear',
    `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_weather_farm_unit` FOREIGN KEY (`farm_unit_id`)
        REFERENCES `farm_units` (`id`) ON DELETE SET NULL,
    INDEX `idx_weather_time` (`recorded_at`),
    INDEX `idx_weather_unit_time` (`farm_unit_id`, `recorded_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- Table 8: alert_thresholds
-- Documented biological warning and critical safety bounds per species and stage
-- Kept separate from observations and AI predictions.
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `alert_thresholds` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `species_id` VARCHAR(64) NOT NULL,
    `stage_id` INT NULL,
    `parameter_id` VARCHAR(64) NOT NULL,
    `unit` VARCHAR(32) NOT NULL,
    `warning_low` DECIMAL(10, 4) NULL,
    `critical_low` DECIMAL(10, 4) NULL,
    `warning_high` DECIMAL(10, 4) NULL,
    `critical_high` DECIMAL(10, 4) NULL,
    `provenance_source` VARCHAR(255) NOT NULL,
    `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_threshold_species` FOREIGN KEY (`species_id`)
        REFERENCES `species` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_threshold_stage` FOREIGN KEY (`stage_id`)
        REFERENCES `species_growth_stages` (`id`) ON DELETE SET NULL,
    UNIQUE KEY `uq_species_stage_param` (`species_id`, `stage_id`, `parameter_id`),
    INDEX `idx_threshold_lookup` (`species_id`, `parameter_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- Table 9: alert_notifications
-- Real-time safety events triggered when readings cross thresholds
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `alert_notifications` (
    `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
    `farm_unit_id` INT NOT NULL,
    `species_id` VARCHAR(64) NOT NULL,
    `parameter_id` VARCHAR(64) NOT NULL,
    `severity` ENUM('info', 'warning', 'critical') NOT NULL,
    `observed_value` DECIMAL(12, 4) NOT NULL,
    `threshold_limit` DECIMAL(12, 4) NOT NULL,
    `unit` VARCHAR(32) NOT NULL,
    `message` TEXT NOT NULL,
    `triggered_at` TIMESTAMP NOT NULL,
    `is_acknowledged` BOOLEAN NOT NULL DEFAULT FALSE,
    `acknowledged_at` TIMESTAMP NULL,
    `acknowledged_by` VARCHAR(100) NULL,
    `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_alert_farm_unit` FOREIGN KEY (`farm_unit_id`)
        REFERENCES `farm_units` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_alert_species` FOREIGN KEY (`species_id`)
        REFERENCES `species` (`id`) ON DELETE RESTRICT,
    INDEX `idx_alert_unit_time` (`farm_unit_id`, `triggered_at`),
    INDEX `idx_alert_sev_ack` (`severity`, `is_acknowledged`),
    INDEX `idx_alert_param` (`parameter_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ==============================================================================
-- INITIAL SEED DATA
-- Domains, 12 Core Species, Growth Stages, Seed Farm Units & Baseline Thresholds
-- ==============================================================================

-- 1. Insert Domains
INSERT INTO `domains` (`id`, `code`, `name`, `description`) VALUES
(1, 'aquaculture', 'Aquaculture & Hydro-biological Systems', 'Freshwater and brackish finfish cultivation including ponds, raceways and biofloc tanks'),
(2, 'poultry', 'Poultry & Avian Production Systems', 'Broiler, layer, desi and turkey poultry farming under controlled or semi-open housing'),
(3, 'mushroom', 'Controlled-Environment Mushroom Cultivation', 'Solid-state substrate fungal cultivation across spawn-run, pinning and fruiting cropping rooms')
ON DUPLICATE KEY UPDATE `name` = VALUES(`name`), `description` = VALUES(`description`);

-- 2. Insert 12 Core Species
INSERT INTO `species` (`id`, `domain_id`, `common_name`, `scientific_name`, `primary_purpose`, `is_core_species`, `provenance_note`) VALUES
-- Aquaculture (1 to 4)
('tilapia', 1, 'Tilapia', 'Oreochromis niloticus', 'High-density commercial freshwater/brackish finfish meat production', TRUE, 'FAO Cultured Aquatic Species Fact Sheet; Validated by Universidad de Cordoba Colombia 2024 Dataset'),
('rohu', 1, 'Rohu', 'Labeo rohita', 'Major Indian freshwater food carp; column feeding in polyculture', TRUE, 'ICAR-CIFA Standards; Validated by FWI Farm Data India (13,567 observations)'),
('catla', 1, 'Catla', 'Catla catla', 'Fast-growing major Indian surface-feeding food carp', TRUE, 'ICAR-CIFA Standards; Validated by FWI Farm Data India'),
('common_carp', 1, 'Common Carp', 'Cyprinus carpio', 'Benthic bottom-foraging resilient freshwater food fish', TRUE, 'FAO Species Profile; Freshwater Fishpond Multisensor Dataset (Zenodo 19210095)'),

-- Poultry (5 to 8)
('broiler_chicken', 2, 'Broiler Chicken', 'Gallus gallus domesticus', 'Rapid industrial meat production (Cobb 500, Ross 308, ICAR PB-1/PB-2)', TRUE, 'ICAR Directorate of Poultry Research; Validated by Mendeley Broiler Dataset m9nsjhtsph/1'),
('layer_chicken', 2, 'Layer Chicken', 'Gallus gallus domesticus', 'Commercial table egg production (BV-300, Hy-Line, IWN/IWP)', TRUE, 'Hy-Line Management Guides & ICAR DPR; Validated by Commercial Layer Egg Production Dataset'),
('country_chicken_desi', 2, 'Country Chicken (Desi)', 'Gallus gallus domesticus', 'Indigenous meat and rural dual-purpose (Aseel, Kadaknath, Vanaraja)', TRUE, 'ICAR-DPR Indigenous Germplasm Standards (pdonpoultry.org); Reference norms'),
('turkey', 2, 'Turkey', 'Meleagris gallopavo', 'Premium lean meat production (Broad Breasted White, CARI-Virat)', TRUE, 'ICAR-CARI Central Avian Research Institute Standards; Reference norms'),

-- Mushroom Farming (9 to 12)
('oyster_mushroom', 3, 'Oyster Mushroom', 'Pleurotus ostreatus', 'Edible sporocarps on pasteurized agricultural straw/cotton waste', TRUE, 'ICAR-DMR Solan Standards; Validated by Mendeley Dataset hf55tkx489/1 and Elsevier ATECH 2024'),
('button_mushroom', 3, 'Button Mushroom', 'Agaricus bisporus', 'Fresh and canned white/brown button mushrooms on composted substrate', TRUE, 'ICAR-DMR Directorate of Mushroom Research Package of Practices; Reference norms'),
('milky_mushroom', 3, 'Milky Mushroom', 'Calocybe indica', 'Heat-tolerant tropical white mushroom with extended ambient shelf life', TRUE, 'ICAR-DMR & TNAU Cultivation Guides; Reference norms'),
('shiitake', 3, 'Shiitake', 'Lentinula edodes', 'High-value gourmet and medicinal mushroom on hardwood sawdust blocks', TRUE, 'ICAR-DMR Hardwood Substrate Technical Bulletins; Reference norms')
ON DUPLICATE KEY UPDATE `common_name` = VALUES(`common_name`), `scientific_name` = VALUES(`scientific_name`), `primary_purpose` = VALUES(`primary_purpose`);

-- 3. Insert Key Growth Stages for Core Species
INSERT INTO `species_growth_stages` 
(`species_id`, `stage_code`, `stage_name`, `stage_order`, `duration_days_min`, `duration_days_max`, `temp_min_c`, `temp_optimal_c`, `temp_max_c`, `humidity_or_do_min`, `humidity_or_do_optimal`, `humidity_or_do_max`, `reference_provenance`, `notes`) VALUES
-- Tilapia
('tilapia', 'fry_nursery', 'Nursery Fry & Fingerling', 1, 14, 28, 26.00, 28.50, 31.00, 4.00, 6.00, 9.00, 'FAO Tilapia Fact Sheet', 'DO measured in mg/L. High stocking density nursery tanks.'),
('tilapia', 'grow_out', 'Pond Grow-Out', 2, 90, 150, 25.00, 28.00, 31.50, 3.50, 5.50, 8.50, 'Universidad de Cordoba 2024 / FAO', 'DO in mg/L. Target market weight 350-500g.'),

-- Rohu
('rohu', 'fingerling_rearing', 'Fingerling Rearing', 1, 30, 60, 24.00, 28.00, 31.00, 4.50, 6.50, 8.50, 'ICAR-CIFA Standards', 'DO in mg/L. High sensitivity to sudden oxygen crashes.'),
('rohu', 'grow_out', 'Polyculture Grow-Out', 2, 180, 300, 24.00, 29.00, 31.50, 4.00, 6.00, 8.50, 'ICAR-CIFA / FWI India Dataset', 'DO in mg/L. Column feeder in composite carp culture.'),

-- Catla
('catla', 'fingerling_rearing', 'Fingerling Rearing', 1, 30, 60, 25.00, 29.00, 32.00, 5.00, 7.00, 9.00, 'ICAR-CIFA Standards', 'DO in mg/L. Fast-growing surface feeder.'),
('catla', 'grow_out', 'Polyculture Grow-Out', 2, 180, 270, 25.00, 29.50, 32.00, 4.50, 6.50, 9.00, 'ICAR-CIFA / FWI India Dataset', 'DO in mg/L. High oxygen demand; sensitive to asphyxiation.'),

-- Common Carp
('common_carp', 'grow_out', 'Freshwater Grow-Out', 1, 120, 240, 20.00, 25.00, 28.00, 3.00, 5.50, 8.00, 'FAO Fisheries Fact Sheet', 'DO in mg/L. Hardy benthic feeder with wide thermal tolerance.'),

-- Broiler Chicken
('broiler_chicken', 'brooding_starter', 'Brooding (Week 1)', 1, 0, 7, 31.00, 33.00, 34.50, 55.00, 65.00, 70.00, 'Cobb 500 / ICAR-DPR Standards', 'RH in %. Requires warm brooding temperatures to prevent chilling.'),
('broiler_chicken', 'growing', 'Grower Phase (Week 2-3)', 2, 8, 21, 24.00, 27.00, 29.00, 50.00, 60.00, 70.00, 'Cobb 500 / Mendeley m9nsjhtsph', 'RH in %. Rapid feathering and skeleton development.'),
('broiler_chicken', 'finishing', 'Finisher Phase (Week 4-6)', 3, 22, 42, 18.00, 21.00, 24.00, 50.00, 60.00, 70.00, 'Mendeley m9nsjhtsph / ICAR-DPR', 'RH in %. Highly vulnerable to heat stress and ammonia >20 ppm.'),

-- Layer Chicken
('layer_chicken', 'pullet_rearing', 'Pullet Rearing', 1, 0, 126, 20.00, 24.00, 28.00, 50.00, 60.00, 70.00, 'Hy-Line Management Guide', 'RH in %. Target body weight uniformity before onset of lay.'),
('layer_chicken', 'peak_lay', 'Peak Laying Production', 2, 127, 350, 18.00, 22.00, 25.00, 50.00, 60.00, 68.00, 'Hy-Line Guide / Commercial Layer Telemetry', 'RH in %. 16h photoperiod. Heat stress >28°C causes shell thinning.'),

-- Country Chicken (Desi)
('country_chicken_desi', 'growing_foraging', 'Rural Backyard Growing', 1, 14, 120, 16.00, 26.00, 35.00, 40.00, 60.00, 75.00, 'ICAR-DPR Native Germplasm Standards', 'Hardy indigenous lines (Aseel, Kadaknath, Vanaraja).'),

-- Turkey
('turkey', 'poults_brooding', 'Poults Brooding (Week 1-4)', 1, 0, 28, 32.00, 35.00, 36.50, 55.00, 65.00, 70.00, 'ICAR-CARI Technical Bulletins', 'RH in %. Requires higher brooding heat than chickens.'),
('turkey', 'growing_finishing', 'Grower & Finisher', 2, 29, 140, 16.00, 20.00, 24.00, 50.00, 60.00, 70.00, 'ICAR-CARI Izatnagar Standards', 'Sensitive to heat prostration and respiratory mycoplasmosis.'),

-- Oyster Mushroom
('oyster_mushroom', 'spawn_run', 'Vegetative Colonization (Spawn Run)', 1, 14, 21, 23.00, 25.00, 28.00, 65.00, 70.00, 75.00, 'Mendeley hf55tkx489 / Elsevier ATECH 2024', 'Dark room (0 lux), high CO2 tolerated (>2500 ppm). Substrate moisture 65-70%.'),
('oyster_mushroom', 'fruiting', 'Fruiting & Cropping Flush', 2, 4, 10, 18.00, 21.00, 24.00, 85.00, 90.00, 95.00, 'Mendeley hf55tkx489 / ICAR-DMR', 'RH in %. Requires high RH (85-95%), fresh air (CO2 <800 ppm), 800-1200 lux light.'),

-- Button Mushroom
('button_mushroom', 'spawn_run', 'Compost Colonization', 1, 12, 14, 22.00, 24.00, 25.50, 65.00, 68.00, 72.00, 'ICAR-DMR Solan Standards', 'Substrate temp 23-25°C. High CO2 (5000-10000 ppm).'),
('button_mushroom', 'fruiting_flush', 'Cropping Flushes', 2, 7, 28, 14.00, 16.50, 18.00, 85.00, 88.00, 92.00, 'ICAR-DMR Solan Standards', 'Cold shock initiation; RH 85-90%; CO2 lowered to <1200 ppm; Dark.'),

-- Milky Mushroom
('milky_mushroom', 'fruiting', 'Tropical Fruiting Phase', 1, 7, 21, 28.00, 32.00, 35.00, 80.00, 85.00, 90.00, 'TNAU / ICAR-DMR Standards', 'Warm tropical species; fails below 25°C; 400-600 lux diffused light.'),

-- Shiitake
('shiitake', 'fruiting', 'Cropping Flush', 1, 7, 14, 15.00, 18.00, 21.00, 80.00, 85.00, 90.00, 'ICAR-DMR Hardwood Standards', 'Sawdust block cold-soak induction; light 500-1000 lux; CO2 <1000 ppm.')
ON DUPLICATE KEY UPDATE `stage_name` = VALUES(`stage_name`), `temp_optimal_c` = VALUES(`temp_optimal_c`);

-- 4. Insert Baseline Operational Farm Units
INSERT INTO `farm_units` 
(`id`, `domain_id`, `current_species_id`, `current_stage_id`, `unit_identifier`, `name`, `unit_type`, `capacity_volume`, `capacity_unit`, `current_stock_count`, `latitude`, `longitude`, `location_name`) VALUES
(1, 1, 'rohu', 2, 'pond_alpha_eluru_01', 'Eluru Demonstration Pond 1', 'earthen_pond', 2500.00, 'm3', 4000, 16.710700, 81.095200, 'Eluru, Andhra Pradesh, India'),
(2, 2, 'broiler_chicken', 3, 'poultry_shed_b1_pune', 'Pune Commercial Broiler Shed 1', 'tunnel_ventilated_shed', 1200.00, 'sqft', 2500, 18.520400, 73.856700, 'Pune, Maharashtra, India'),
(3, 3, 'oyster_mushroom', 2, 'mushroom_tunnel_solan_01', 'Solan Climate Grow Room 1', 'controlled_grow_room', 85.00, 'm3', 450, 30.904500, 77.096700, 'Solan, Himachal Pradesh, India')
ON DUPLICATE KEY UPDATE `name` = VALUES(`name`);

-- 5. Insert Edge Sensor Devices
INSERT INTO `sensor_devices` 
(`id`, `device_uuid`, `farm_unit_id`, `hardware_model`, `mac_address`, `firmware_version`, `status`, `last_heartbeat_at`) VALUES
(1, 'esp32-node-aqua-01', 1, 'ESP32-DevKitV1', '24:0A:C4:00:11:01', '1.0.0', 'online', CURRENT_TIMESTAMP),
(2, 'esp32-node-poultry-01', 2, 'ESP32-DevKitV1', '24:0A:C4:00:11:02', '1.0.0', 'online', CURRENT_TIMESTAMP),
(3, 'esp32-node-mushroom-01', 3, 'ESP32-DevKitV1', '24:0A:C4:00:11:03', '1.0.0', 'online', CURRENT_TIMESTAMP)
ON DUPLICATE KEY UPDATE `status` = VALUES(`status`);

-- 6. Insert Baseline Alert Thresholds
INSERT INTO `alert_thresholds` 
(`species_id`, `stage_id`, `parameter_id`, `unit`, `warning_low`, `critical_low`, `warning_high`, `critical_high`, `provenance_source`) VALUES
-- Aquaculture (Rohu Grow-out)
('rohu', 4, 'dissolved_oxygen', 'mg/L', 4.0000, 2.5000, NULL, NULL, 'ICAR-CIFA Standards & FWI India'),
('rohu', 4, 'water_temperature', '°C', 20.0000, 16.0000, 32.0000, 35.0000, 'ICAR-CIFA Standards'),
('rohu', 4, 'ph_level', 'pH', 6.8000, 6.0000, 8.5000, 9.5000, 'ICAR-CIFA Standards'),

-- Tilapia Grow-out
('tilapia', 2, 'dissolved_oxygen', 'mg/L', 3.5000, 1.5000, NULL, NULL, 'FAO Tilapia Factsheet & Univ de Cordoba 2024'),
('tilapia', 2, 'water_temperature', '°C', 22.0000, 18.0000, 32.0000, 36.0000, 'FAO Tilapia Factsheet'),

-- Broiler Finisher
('broiler_chicken', 7, 'indoor_temperature', '°C', 16.0000, 12.0000, 26.0000, 32.0000, 'Cobb 500 & Mendeley m9nsjhtsph'),
('broiler_chicken', 7, 'relative_humidity', '%', 45.0000, 35.0000, 70.0000, 85.0000, 'Mendeley m9nsjhtsph'),
('broiler_chicken', 7, 'ammonia_ppm', 'ppm', NULL, NULL, 15.0000, 25.0000, 'ICAR-DPR Standards'),

-- Oyster Mushroom Fruiting (7 standardized parameters: Temp, RH, Moisture, MQ-135, N, P, K)
('oyster_mushroom', 12, 'indoor_temperature', '°C', 16.0000, 12.0000, 24.0000, 28.0000, 'Mendeley hf55tkx489 / Elsevier ATECH 2024'),
('oyster_mushroom', 12, 'relative_humidity', '%', 82.0000, 75.0000, 98.0000, 100.0000, 'ICAR-DMR & Elsevier ATECH 2024'),
('oyster_mushroom', 12, 'nitrogen_mg_kg', 'mg/kg', 30.0000, 10.0000, 250.0000, 400.0000, 'Provisional configurable NPK probe bounds (requires substrate calibration)'),
('oyster_mushroom', 12, 'phosphorus_mg_kg', 'mg/kg', 15.0000, 5.0000, 120.0000, 200.0000, 'Provisional configurable NPK probe bounds (requires substrate calibration)'),
('oyster_mushroom', 12, 'potassium_mg_kg', 'mg/kg', 40.0000, 15.0000, 300.0000, 500.0000, 'Provisional configurable NPK probe bounds (requires substrate calibration)')
ON DUPLICATE KEY UPDATE `warning_low` = VALUES(`warning_low`), `critical_low` = VALUES(`critical_low`);
