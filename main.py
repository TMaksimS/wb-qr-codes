import io

import qrcode
from barcode import Code128
from barcode.writer import ImageWriter
from PIL import Image, ImageDraw, ImageFont


class CodeCreator:
    def __init__(self, width: int = 580, height: int = 400):
        self._width = width
        self._height = height
        self._text_barcode = False
        self._rotate = 90
        self._qr_code_version = 1
        self._qr_code_box_size = 12
        self._qr_code_border = 0

    def create_image_with_codes(
        self, qr_code_data: str, barcode_data: str, part_a_data: str, part_b_data: str
    ) -> io.BytesIO:
        image = Image.new("RGB", (self._width, self._height), color="white")

        image_text_WB = Image.open("WB-text.png")
        image.paste(image_text_WB, (45, self._height // 2 - image_text_WB.height // 2))

        qr_code = self._create_qr_code(qr_code_data)
        image_qr_code = Image.open(qr_code)
        image_qr_code = image_qr_code.crop()
        image.paste(
            image_qr_code.rotate(self._rotate, expand=True),
            (
                self._width // 2 - image_qr_code.width // 2,
                self._height // 2 - image_qr_code.height // 2,
            ),
        )
        image_qr_code.thumbnail(
            (image_qr_code.width // 2.5, image_qr_code.height // 2.5)
        )
        image_qr_code = image_qr_code.rotate(self._rotate, expand=True)
        image.paste(image_qr_code, (10, 10))
        image.paste(image_qr_code, (10, 390 - image_qr_code.height))
        image.paste(image_qr_code, (self._width - (image_qr_code.width + 10), 10))
        image.paste(
            image_qr_code,
            (self._width - (image_qr_code.width + 10), 390 - image_qr_code.height),
        )

        generate_barcode = self._create_barcode(barcode_data)
        barcode_image = Image.open(generate_barcode)
        resized_image_barcode = barcode_image.resize(
            (350, 65), Image.Resampling.LANCZOS
        )
        image.paste(
            resized_image_barcode,
            ((self._width // 2 - resized_image_barcode.width // 2), -5),
        )
        image.paste(
            resized_image_barcode,
            (
                (self._width // 2 - resized_image_barcode.width // 2),
                405 - resized_image_barcode.height,
            ),
        )

        part_a = self._draw_text_boxed(part_a_data, 110, 30).rotate(
            self._rotate, expand=True
        )
        part_b = self._draw_text_boxed(part_b_data, 110, 45).rotate(
            self._rotate, expand=True
        )
        image.paste(part_a, (460, (self._height // 2) - part_a.height // 2))
        image.paste(part_b, (500, (self._height // 2) - part_b.height // 2))

        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        buffer.seek(0)
        return buffer

    def _create_barcode(self, str_barcode: str) -> io.BytesIO:
        """
        Creates a barcode image from the given string.

        Args:
            str_barcode (str): The string to encode in the barcode.

        Returns:
            io.BytesIO: The barcode image as a BytesIO object.
        """
        code = Code128(str_barcode, writer=ImageWriter())
        buffer = io.BytesIO()
        code.write(buffer, options={"write_text": self._text_barcode})
        return buffer

    def _create_qr_code(self, data: str) -> io.BytesIO:
        """
        Creates a QR code image from the given data.

        Args:
            data (str): The data to encode in the QR code.

        Returns:
            io.BytesIO: The QR code image as a BytesIO object.
        """
        a = qrcode.QRCode(
            version=self._qr_code_version,
            error_correction=qrcode.ERROR_CORRECT_L,
            box_size=self._qr_code_box_size,
            border=self._qr_code_border,
        )

        a.add_data(data)
        a.make(fit=True)

        img = a.make_image(fill_color="black", back_color="white")
        buffer = io.BytesIO()

        img.save(buffer)
        return buffer

    def _draw_text_boxed(self, text: str, width: int, height: int) -> Image:
        """
        Draws a text box with the given text, width, and height.

        Args:
            text (str): The text to draw.
            width (int): The width of the text box.
            height (int): The height of the text box.

        Returns:
            Image: The image with the text box.
        """
        image = Image.new("RGB", (width, height), "white")
        draw = ImageDraw.Draw(image)
        font_size = 1
        font = ImageFont.load_default(font_size)

        while True:
            bbox = draw.textbbox((0, 0), text, font=font)
            if bbox[2] - bbox[0] < width and bbox[3] - bbox[1] < height:
                font_size += 1
                font = ImageFont.load_default(font_size)
            else:
                font = ImageFont.load_default(font_size - 1)
                break

        draw.text((0, 0), text, font=font, fill="black")
        return image


if __name__ == "__main__":
    buffer = CodeCreator().create_image_with_codes(
        qr_code_data="*COOAFLp1",
        barcode_data="*COOAFLp1",
        part_a_data="3817656",
        part_b_data="0314",
    )
    image = Image.open(buffer)
    image.show()
