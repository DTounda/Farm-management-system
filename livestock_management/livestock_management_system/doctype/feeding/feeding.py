# Copyright (c) 2026, lesly and contributors
# For license information, please see license.txt


import frappe
from frappe.model.document import Document


class Feeding(Document):

    # This runs when the feeding document is submitted
    def on_submit(self):

        # If this feeding is for one specific animal
        if self.entry_type == "Individual":
            self.apply_to_animal(self.animal_id)

        # If this feeding is for a whole group, apply it to every animal in that group
        elif self.entry_type == "Group":
            animal_names = frappe.get_all('Livestock', filters={'animal_group': self.group_id}, pluck='name')
            for animal_name in animal_names:
                self.apply_to_animal(animal_name)

    # This runs when the feeding document is cancelled — it reverses everything
    def on_cancel(self):

        if self.entry_type == "Individual":
            self.reverse_from_animal(self.animal_id)

        elif self.entry_type == "Group":
            animal_names = frappe.get_all('Livestock', filters={'animal_group': self.group_id}, pluck='name')
            for animal_name in animal_names:
                self.reverse_from_animal(animal_name)

    # This is the actual logic that updates one animal when a feeding is submitted
    def apply_to_animal(self, animal_name):
        animal = frappe.get_doc('Livestock', animal_name)

        # Add the cost of this feeding to the animal's total feeding cost
        animal.total_feeding_cost += self.total_cost

        # Add a row to the animal's feeding history
        # We save the name of this document so we can find this exact row if cancelled
        animal.append('feeding_history', {
            'feeding_date': self.feeding_date,
            'feeding_account': self.feeding_account,
            'product': self.product,
            'valuation_rate': self.valuation_rate,
            'quantity': self.quantity,
            'total_cost': self.total_cost,
            'source_document': self.name,
        })

        animal.save()

        # Recalculate what this animal is worth now that feeding costs have changed
        animal.update_closing_valuation()

    # This is the logic that reverses the feeding when it is cancelled
    def reverse_from_animal(self, animal_name):
        animal = frappe.get_doc('Livestock', animal_name)

        # Subtract the cost since we are reversing this feeding
        animal.total_feeding_cost -= self.total_cost

        # Remove only the history row that came from this specific document
        animal.feeding_history = [
            row for row in animal.feeding_history
            if row.get('source_document') != self.name
        ]

        animal.save()

        # Recalculate the animal's value after removing this cost
        animal.update_closing_valuation()
        
        