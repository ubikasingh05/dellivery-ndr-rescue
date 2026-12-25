"""In-memory stand-in for the TMS, used by tests and the eval script."""


class FakeTMS:
    def __init__(self, reason="CUSTOMER_NOT_REACHABLE", city="Mumbai", lang=None, phone="9000000000"):
        self.writes = []
        self.ndr = {"ndr_id": "N-" + phone, "awb": "A-" + phone, "brand": "Plum",
                    "reason_code": reason, "cod_amount": 499,
                    "customer": {"name": "Asha Rao", "phone": phone, "preferred_language": lang},
                    "address": {"line1": "1, MG Road", "city": city, "pincode": "400013"}}

    def ndr_for(self, awb):
        return {"data": [self.ndr]}

    def shipment(self, awb):
        return {"opted_out": False}

    def pincode(self, pin):
        return {"valid": True, "serviceable": True}

    def reattempt(self, awb, ndr_id, date, slot, note=""):
        self.writes.append(("reattempt", date, slot))

    def update_address(self, awb, ndr_id, address):
        self.writes.append(("address_update", address))

    def prepaid(self, awb, ndr_id):
        self.writes.append(("prepaid",))

    def rto(self, awb, ndr_id, reason):
        self.writes.append(("rto",))

    def opt_out(self, awb):
        self.writes.append(("opt_out",))
