-- CreateTable
CREATE TABLE `pizza_sizes` (
    `id` CHAR(36) NOT NULL,
    `name` ENUM('P', 'M', 'G', 'FAMILIA') NOT NULL,
    `slices` INTEGER NOT NULL,
    `diameter_cm` DECIMAL(5, 2) NOT NULL,
    `display_order` INTEGER NOT NULL DEFAULT 0,
    `is_active` BOOLEAN NOT NULL DEFAULT true,
    `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    `updated_at` DATETIME(3) NOT NULL,
    `deleted_at` DATETIME(3) NULL,
    `unit_id` CHAR(36) NOT NULL,

    INDEX `pizza_sizes_deleted_at_idx`(`deleted_at`),
    UNIQUE INDEX `pizza_sizes_name_unit_id_key`(`name`, `unit_id`),
    PRIMARY KEY (`id`)
) DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- AddForeignKey
ALTER TABLE `crust_prices` ADD CONSTRAINT `crust_prices_size_id_fkey` FOREIGN KEY (`size_id`) REFERENCES `pizza_sizes`(`id`) ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE `pizza_sizes` ADD CONSTRAINT `pizza_sizes_unit_id_fkey` FOREIGN KEY (`unit_id`) REFERENCES `units`(`id`) ON DELETE RESTRICT ON UPDATE CASCADE;
