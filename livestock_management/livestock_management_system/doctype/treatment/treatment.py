# Copyright (c) 2026, lesly and contributors
# For license information, please see license.txt


import frappe
from frappe.model.document import Document


class Treatment(Document):

    # This runs when the treatment document is submitted
    def on_submit(self):

        # If this treatment is for one specific animal
        if self.entry_type == "Individual":
            self.apply_to_animal(self.animal_id)

        # If this treatment is for a whole group, apply it to every animal in that group
        elif self.entry_type == "Group":
            animal_names = frappe.get_all('Livestock', filters={'animal_group': self.group_id}, pluck='name')
            for animal_name in animal_names:
                self.apply_to_animal(animal_name)

    # This runs when the treatment document is cancelled — it reverses everything
    def on_cancel(self):

        if self.entry_type == "Individual":
            self.reverse_from_animal(self.animal_id)

        elif self.entry_type == "Group":
            animal_names = frappe.get_all('Livestock', filters={'animal_group': self.group_id}, pluck='name')
            for animal_name in animal_names:
                self.reverse_from_animal(animal_name)

    # This is the actual logic that updates one animal when a treatment is submitted
    def apply_to_animal(self, animal_name):
        animal = frappe.get_doc('Livestock', animal_name)

        # Add the cost of this treatment to the animal's total treatment cost
        animal.total_treatment_cost += self.total_cost

        # Add a row to the animal's treatment history so we can see all past treatments
        # We save the name of this document so we can find this exact row if cancelled
        animal.append('treatment_history', {
            'veterinarian': self.veterinarian,
            'treatment_date': self.treatment_date,
            'product': self.product,
            'valuation_rate': self.valuation_rate,
            'quantity': self.quantity,
            'total_cost': self.total_cost,
            'source_document': self.name,
        })

        animal.save()

        # Recalculate what this animal is worth now that treatment costs have changed
        animal.update_closing_valuation()

    # This is the logic that reverses the treatment when it is cancelled
    def reverse_from_animal(self, animal_name):
        animal = frappe.get_doc('Livestock', animal_name)

        # Subtract the cost since we are reversing this treatment
        animal.total_treatment_cost -= self.total_cost

        # Remove only the history row that came from this specific document
        # This is safer than matching by date or cost which could accidentally remove the wrong row
        animal.treatment_history = [
            row for row in animal.treatment_history
            if row.get('source_document') != self.name
        ]

        animal.save()

        # Recalculate the animal's value after removing this cost
        animal.update_closing_valuation()
        
        