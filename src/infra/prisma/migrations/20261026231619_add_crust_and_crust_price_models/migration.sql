-- CreateTable
CREATE TABLE `crusts` (
    `id` CHAR(36) NOT NULL,
    `name` VARCHAR(100) NOT NULL,
    `description` TEXT NULL,
    `is_active` BOOLEAN NOT NULL DEFAULT true,
    `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    `updated_at` DATETIME(3) NOT NULL,
    `deleted_at` DATETIME(3) NULL,
    `unit_id` CHAR(36) NOT NULL,

    INDEX `crusts_deleted_at_idx`(`deleted_at`),
    PRIMARY KEY (`id`)
) DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- CreateTable
CREATE TABLE `crust_prices` (
    `id` CHAR(36) NOT NULL,
    `crust_id` CHAR(36) NOT NULL,
    `size_id` CHAR(36) NOT NULL,
    `price` DECIMAL(10, 2) NOT NULL,

    UNIQUE INDEX `crust_prices_crust_id_size_id_key`(`crust_id`, `size_id`),
    PRIMARY KEY (`id`)
) DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- AddForeignKey
ALTER TABLE `crusts` ADD CONSTRAINT `crusts_unit_id_fkey` FOREIGN KEY (`unit_id`) REFERENCES `units`(`id`) ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE `crust_prices` ADD CONSTRAINT `crust_prices_crust_id_fkey` FOREIGN KEY (`crust_id`) REFERENCES `crusts`(`id`) ON DELETE RESTRICT ON UPDATE CASCADE;
