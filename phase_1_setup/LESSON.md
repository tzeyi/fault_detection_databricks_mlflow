# Phase 1: Setup and sensor data

**Goal:** a schema, a volume, and eight months of raw files from 120 pumps.

**Read:** `01_setup_and_generate.py`, then `pdm/simulate.py`.

## The idea

Real sensor data with recorded failures is hard to get, so we simulate it. Knowing exactly how the data
was made has a benefit: you can check whether the model found the pattern you put in.

## Look for these in the code

- **`catalog.schema.table`** is how Unity Catalog names everything. A **volume** is the same idea for files.
- **`dbutils.widgets`** turns a notebook into something with parameters, so a job can run it.
- **`_simulate_machine`** decides the difficulty. 15% of failures give no warning, and healthy pumps have
  harmless episodes that look like trouble.
- **`add_mess`** adds duplicates, missing values, `-999` codes, unknown machines and late rows. Phase 3
  must handle every one of them.

## Check yourself

1. Why can no model ever catch every failure in this data?
2. Which columns in `maintenance.csv` would be dangerous to give to the model, and why?

## Try it

Chart `vibration_mm_s` for the pump shown in the last cell. Can you see the failure coming by eye?
How many days ahead?

## In an interview

**"What would you ask a customer before building this?"**

What a failure costs, who acts on an alert and how fast, and whether past failures were recorded reliably. Without failure records there is nothing to learn from.
