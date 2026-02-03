import asyncio
import datetime
import io
import multiprocessing

import pymupdf
import qrcode
from barcode import Code128
from barcode.writer import ImageWriter
from PIL import Image, ImageDraw, ImageFont

from models import QRCode


class CodeCreator:
    def __init__(self, width: int = 580, height: int = 400):
        self._width = width
        self._height = height
        self._text_barcode = False
        self._rotate = 90
        self._qr_code_version = 1
        self._qr_code_box_size = 12
        self._qr_code_border = 0

    def create_image_with_codes(self, payload: QRCode) -> io.BytesIO:
        image = Image.new("RGB", (self._width, self._height), color="white")

        image_text_WB = Image.open("WB-text.png")
        image.paste(image_text_WB, (45, self._height // 2 - image_text_WB.height // 2))

        qr_code = self._create_qr_code(payload.qr_code_data)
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

        generate_barcode = self._create_barcode(payload.barcode_data)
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

        part_a = self._draw_text_boxed(payload.part_a_data, 110, 30).rotate(
            self._rotate, expand=True
        )
        part_b = self._draw_text_boxed(payload.part_b_data, 110, 45).rotate(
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


class PDFWriterPool:
    """
    A class for creating PDF documents with QR codes and barcodes.

    Attributes:
        document (pymupdf.Document): The PDF document.
        _page_width (int): The width of the PDF page.
        _page_height (int): The height of the PDF page.
        _pool (multiprocessing.Pool): The multiprocessing pool.
        _image_generator (CodeCreator): The code creator.
    """

    def __init__(self, num_processes: int):
        self.document = pymupdf.open()
        self._page_width = 580
        self._page_height = 400
        self._pool = multiprocessing.Pool(num_processes)
        self._image_generator = CodeCreator()

    async def _read_async_data(self, images: list[io.BytesIO]):
        """
        Reads the images asynchronously.

        Args:
            images (list[io.BytesIO]): The list of images.

        Yields:
            io.BytesIO: The next image.
        """
        for i in images:
            yield i

    async def _write_page(self, image: io.BytesIO):
        """
        Writes a page to the PDF document.

        Args:
            image (io.BytesIO): The image to write.
        """
        page = self.document.new_page(width=self._page_width, height=self._page_height)
        page.insert_image(
            pymupdf.Rect(0, 0, self._page_width, self._page_height),
            stream=image.getvalue(),
        )

    async def create_document(self, payload: list[QRCode]):
        """
        Creates a PDF document from a list of QR codes.

        Args:
            payload (list[QRCode]): The list of QR codes.
        """
        time_start = datetime.datetime.now()
        images = self._create_images(payload)
        time_end = datetime.datetime.now()
        print(f"Image creation time: {time_end - time_start}")
        async for image in self._read_async_data(images):
            await self._write_page(image)
        self.save_document()

    def _create_images(self, payload: list[QRCode]) -> list[io.BytesIO]:
        """
        Creates a list of images from a list of QR codes.

        Args:
            payload (list[QRCode]): The list of QR codes.

        Returns:
            list[io.BytesIO]: The list of images.
        """
        return self._pool.map(
            self._image_generator.create_image_with_codes,
            payload,
        )

    def save_document(self):
        """
        Saves the document to a file.
        """
        self.document.save("output.pdf")
        self.document.close()

    def save_file_as_io(self) -> io.BytesIO:
        """
        Saves the document to a BytesIO object.

        Returns:
            io.BytesIO: The BytesIO object.
        """
        output = io.BytesIO()
        self.document.save(output)
        self.document.close()
        output.seek(0)
        return output


async def main(num_processes: int = 1):
    """
    Main function.

    Args:
        num_processes (int): The number of processes to use.
    """
    items = []
    for i in range(1001):
        payload = {
            "qr_code_data": "*COOAFLp",
            "barcode_data": "*COOAFLp",
            "part_a_data": "3817656",
            "part_b_data": "0314",
        }
        items.append(QRCode(**payload))
    time_start = datetime.datetime.now()
    await PDFWriterPool(num_processes).create_document(items)
    time_end = datetime.datetime.now()
    print(f"duration: {time_end - time_start}")


if __name__ == "__main__":
    asyncio.run(main(1))
