from pydantic import BaseModel


class QRCode(BaseModel):
    """
    QRCode model

    Attributes:
        qr_code_data (str): The data encoded in the QR code.
        barcode_data (str): The data encoded in the barcode.
        part_a_data (str): The data encoded in the first part integers.
        part_b_data (str): The data encoded in the second part integers.
    """

    qr_code_data: str
    barcode_data: str
    part_a_data: str
    part_b_data: str
