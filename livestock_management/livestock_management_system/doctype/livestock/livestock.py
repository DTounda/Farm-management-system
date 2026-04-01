# Copyright (c) 2026, lesly and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class Livestock(Document):

    # This runs automatically every time a new animal is saved for the first time
    def after_insert(self):

        # Find the group this animal belongs to and add 1 to its count
        animal_group = frappe.get_doc("Animal Group", self.animal_group)
        animal_group.number_of_animals = (animal_group.number_of_animals or 0) + 1
        animal_group.save()

        # When a new animal enters the farm, we record it financially
        # We get the accounts to use from the settings the admin configured
        settings = frappe.get_single("Livestock Account Settings")

        # Create a new Journal Entry to record the animal's opening value
        jv = frappe.new_doc('Journal Entry')
        jv.voucher_type = 'Journal Entry'
        jv.posting_date = frappe.utils.today()

        # Debit side — the farm gains an asset (the animal)
        jv.append('accounts', {
            'account': settings.debit_account,
            'debit_in_account_currency': self.opening_valuation_rate,
            'credit_in_account_currency': 0,
        })

        # Credit side — something was given up to get the animal (cash or liability)
        jv.append('accounts', {
            'account': settings.credit_account,
            'debit_in_account_currency': 0,
            'credit_in_account_currency': self.opening_valuation_rate,
        })

        jv.save()
        jv.submit()

    # This recalculates what the animal is worth today
    # It is called every time a treatment or feeding is submitted or cancelled
    def update_closing_valuation(self):
        self.closing_valuation_rate = (
            self.opening_valuation_rate + self.total_treatment_cost + self.total_feeding_cost     
        )    # what the animal cost when it arrived plus all medical costs since then plus all feeding costs since then
        self.save()