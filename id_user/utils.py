from django.core.files.storage import default_storage
from django.conf import settings
from os.path import join

import io
import math

from PIL import Image, ImageDraw, ImageFont, ImageEnhance
from string import ascii_letters
import textwrap
import enum
import re
import qrcode
from pathlib import Path
from vobject import vCard

# dashboard
from .models import IDUser
from django.db.models import Count, Q
from django.utils import timezone
from calendar import monthrange, month_abbr
from datetime import datetime

def get_dashboard():
    query = IDUser.objects.all()
    data = {
        'members_count': query.count(),
    }

    today_yr = timezone.now().year

    kwargs = {}

    for month in range(1, 13):
        _, ld = monthrange(today_yr, month)
        month_fd = datetime(today_yr, month, 1)
        month_ld = datetime(today_yr, month, ld)

        aware_month_fd = timezone.make_aware(month_fd)
        aware_month_ld = timezone.make_aware(month_ld)

        kwargs[month_abbr[month]] = Count('id', filter=Q(register_date__range=(aware_month_fd, aware_month_ld)))

    
    data['members_count_overview'] = query.aggregate(**kwargs)
    return data

def get_storage_folder_hier(dir, dirs=None, hiers=[]):
    """
        collects all folders and files inside directory 
        in postorder manner and store
        it in hiers array as memo
    """
    if not dirs:
        folders, files = default_storage.listdir(dir)
    else:
        folders, files = dirs

    for folder in folders:
        folder_dir = join(dir, folder, '')
        hiers.append(folder_dir)
        get_storage_folder_hier(folder_dir, dirs=default_storage.listdir(folder_dir), hiers=hiers)
    for file in files:
        file_dir = join(dir, file)
        hiers.append(file_dir)


class IDBOX(enum.Enum):
    PHOTO_ID_BOX = ((667, 232, 960, 522), )
    SIGNATURE_BOX = ((667, 531, 960, 595), )
    QR_BOX = ((726, 339, 942, 554), )

    def __init__(self, box) -> None:
        self.box = box

    def size(self):
        return self.box[2] - self.box[0], self.box[3] - self.box[1]

class ID_FIELDS(enum.Enum):
    # front
    CONTROL_NO = (318, 388)
    POSITION = (336, 446)
    CIRCLE = (318, 503)
    LEGION = (318, 560)
    
    # back
    ADDRESS = (134, 104)
    BIRTH_DATE = (159, 156)
    MOBILE_NO = (143, 198)
    SSS_NO = (132, 246)
    TIN = (307, 246)
    PHILHEALTH = (144, 282)
    BLOOD_TYPE = (352, 282)
    CONTACT_PERSON = (642, 104)
    CONTACT_NO = (648, 168)
    CONTACT_ADDRESS = (641, 243)

def add_border_edge(im, rad):
    w, h = im.size
    act_rad = w if w < h else h
    act_rad /= 2
    act_rad = int(act_rad)
    circle = Image.new('L', (act_rad * 2, act_rad * 2), 0)
    draw = ImageDraw.Draw(circle)
    draw.ellipse((0, 0, act_rad * 2, act_rad * 2), fill=255)
    circle = circle.resize((rad * 2, rad * 2))
    alpha = Image.new('L', im.size, 255)
    c1 = circle.crop((0, 0, rad, rad))
    c2 = circle.crop((rad, 0, rad * 2, rad))
    c3 = circle.crop((0, rad, rad, rad * 2))
    c4 = circle.crop((rad, rad, rad * 2, rad * 2))
    alpha.paste(c1, (0, 0))
    alpha.paste(c2, (w - rad, 0))
    alpha.paste(c3, (0, h - rad))
    alpha.paste(c4, (w - rad, h - rad))
    im.putalpha(alpha)
    return im

def draw_text_down_scale(draw, xy, text, font, fontsize, max_font_w, min_fontsize=1, step=1, *args, **kwargs):
    
    _font = ImageFont.truetype(font, fontsize)
    while fontsize > min_fontsize and _font.getsize(text)[0] > max_font_w:
        fontsize -= step
        _font = ImageFont.truetype(font, fontsize)
    draw.text(xy, text, font=_font, *args, **kwargs)

def wrap_text_by_width(font, text, max_width):
    
    avg_txt_size = sum([font.getsize(c)[0] for c in ascii_letters]) / len(ascii_letters)
    
    max_char = int((max_width) / avg_txt_size)
    
    wrapped_text = textwrap.fill(text, width=max_char)
    return wrapped_text

def draw_wrap__text_down_scale(draw, xy, text, font, fontsize, max_font_w, max_font_h, min_fontsize=1, step=1, *args, **kwargs):    
    _font = ImageFont.truetype(font, fontsize)
    
    w, h = get_text_size(_font, text)
    
    if w > max_font_w:
        text = wrap_text_by_width(_font, text, max_font_w)
    
    w, h = get_text_size(_font, text)
    if fontsize > min_fontsize and h > max_font_h:
        fontsize -= step
        _font = ImageFont.truetype(font, fontsize)
        if _font.getsize(text)[0] > max_font_w:
            draw_wrap__text_down_scale(draw, xy, re.sub('\s+', ' ', text), font, fontsize, max_font_w, max_font_h, min_fontsize, step, *args, **kwargs)
    
    if w <= max_font_w and h <= max_font_h:
        draw.text(xy, text, font=_font, *args, **kwargs)

def get_text_size(font, text):
    width = 0
    height = 0
    
    ascent, descent = font.getmetrics()
    
    lines = text.split('\n')
    
    for line in lines:
        (w, baseline), (offset_x, offset_y) = font.font.getsize(line)
        width = w if w > width else width
        height += offset_y + (ascent - offset_y) + descent
    
    return width, height - descent

class FraternalEaglePHID:
    font = str(Path.joinpath(settings.BASE_DIR, 'id_user/id_template/font.ttf'))

    def __init__(self,
            photo=None,
            signature=None,
            full_name=None,
            control_no=None,
            position=None,
            circle=None,
            legion=None,
            address=None,
            date_of_birth=None,
            mobile_no=None,
            sss_no=None,
            tin=None,
            philhealth=None,
            blood_type=None,
            contact_person=None,
            contact_number=None,
            contact_address=None,
            qr=None, # Image
        ):
        self.photo = photo
        self.signature = signature
        self.full_name = full_name
        self.control_no = control_no
        self.position = position
        self.circle = circle
        self.legion = legion

        self.address = address
        self.date_of_birth = date_of_birth
        self.mobile_no = mobile_no
        self.sss_no = sss_no
        self.tin = tin
        self.philhealth = philhealth
        self.blood_type = blood_type
        self.contact_person = contact_person
        self.contact_number = contact_number
        self.contact_address = contact_address
        self.qr = qr
        
        self.front = Image.open(Path.joinpath(settings.BASE_DIR, 'id_user/id_template/id_front.png'))
        self.front_draw = ImageDraw.Draw(self.front)
        self.back = Image.open(Path.joinpath(settings.BASE_DIR, 'id_user/id_template/id_back.png'))
        self.back_draw = ImageDraw.Draw(self.back)

    def make_front(self):
        _photo = self.photo
        _photo = _photo.convert('RGBA')
        _photo = _photo.resize(IDBOX.PHOTO_ID_BOX.size())
        _photo = add_border_edge(_photo, 9)

        _signature = self.signature
        _signature = _signature.convert('RGBA')
        _signature.thumbnail(IDBOX.SIGNATURE_BOX.size(), Image.ANTIALIAS)


        self.front.paste(_photo, IDBOX.PHOTO_ID_BOX.box, _photo)
        self.front.paste(_signature, (667 + (int(IDBOX.SIGNATURE_BOX.size()[0] / 2)) - int(_signature.size[0] / 2) , 531), _signature)
        draw_text_down_scale(self.front_draw, ID_FIELDS.CONTROL_NO.value, self.control_no or 'N\A', self.font, 32, 256, anchor='lm', stroke_width=1, stroke_fill='black')
        draw_text_down_scale(self.front_draw, ID_FIELDS.POSITION.value, self.position or 'N\A', self.font, 32, 256, anchor='lm', stroke_width=1, stroke_fill='black')
        draw_text_down_scale(self.front_draw, ID_FIELDS.CIRCLE.value, self.circle, self.font, 32, 256, anchor='lm', stroke_width=1, stroke_fill='black')
        draw_text_down_scale(self.front_draw, ID_FIELDS.LEGION.value, self.legion, self.font, 32, 256, anchor='lm', stroke_width=1, stroke_fill='black')

        return self.front
    
    def make_back(self):
        
        _qr = self.qr.resize(IDBOX.QR_BOX.size())
        self.back.paste(_qr, IDBOX.QR_BOX.box)
        draw_wrap__text_down_scale(self.back_draw, ID_FIELDS.ADDRESS.value, self.address, self.font, 15, 370, 57, fill='black', anchor='ls')
        draw_text_down_scale(self.back_draw, ID_FIELDS.BIRTH_DATE.value, self.date_of_birth, self.font, 15, 144, anchor='ls', fill='black')
        draw_text_down_scale(self.back_draw, ID_FIELDS.MOBILE_NO.value, self.mobile_no, self.font, 15, 144, anchor='ls', fill='black')
        draw_text_down_scale(self.back_draw, ID_FIELDS.SSS_NO.value, self.sss_no or 'N\A', self.font, 15, 144, anchor='ls', fill='black')
        draw_text_down_scale(self.back_draw, ID_FIELDS.TIN.value, self.tin or 'N\A', self.font, 15, 144, anchor='ls', fill='black')
        draw_text_down_scale(self.back_draw, ID_FIELDS.PHILHEALTH.value, self.philhealth or 'N\A', self.font, 15, 144, anchor='ls', fill='black')
        draw_text_down_scale(self.back_draw, ID_FIELDS.BLOOD_TYPE.value, self.blood_type or 'N\A', self.font, 15, 144, anchor='ls', fill='black')
        draw_text_down_scale(self.back_draw, ID_FIELDS.CONTACT_PERSON.value, self.contact_person, self.font, 15, 144, anchor='ls', fill='black')
        draw_text_down_scale(self.back_draw, ID_FIELDS.CONTACT_NO.value, self.contact_number, self.font, 15, 144, anchor='ls', fill='black')
        draw_wrap__text_down_scale(self.back_draw, ID_FIELDS.CONTACT_ADDRESS.value, self.contact_address, self.font, 15, 370, 57, fill='black', anchor='ls')

        return self.back


def generate_qr_for_user(fn, tel, photo, uid):
    vc = vCard()
    vc.add('fn')
    vc.add('tel')
    vc.add('photo')
    vc.add('uid')

    vc.fn.value = fn
    vc.tel.value = tel
    vc.photo.value = photo
    vc.uid.value = uid

    return qrcode.make(vc.serialize())

def reduce_opacity(im, opacity):
    """
    Returns an image with reduced opacity.
    Taken from http://aspn.activestate.com/ASPN/Cookbook/Python/Recipe/362879
    """
    assert opacity >= 0 and opacity <= 1
    if im.mode != 'RGBA':
        im = im.convert('RGBA')
    else:
        im = im.copy()
    alpha = im.split()[3]
    alpha = ImageEnhance.Brightness(alpha).enhance(opacity)
    im.putalpha(alpha)
    return im

def add_watermark(img, logo, opac):
    im_w, im_h = img.size
    log_w, log_h = logo.size

    rows = math.ceil(im_h / log_h)
    cols = math.ceil(im_w / log_h)

    logos = Image.new('RGBA', (log_w * cols, log_h * rows), color=(255, 255, 255, 0))
    lsw, lsh = logos.size

    py = 0
    for i in range(rows):
        px = 0
        for j in range(cols):
            logos.paste(logo, (px, py), logo)
            px += log_w
        py += log_h

    logos = reduce_opacity(logos, opac)

    img.paste(logos, (0 - int((lsw - im_w) / 2), 0 - int((lsh - im_h) / 2)), logos)

    return img

def image_to_byte_io(img, format=None):
    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format=img.format or format or 'PNG')
    img_byte_arr.seek(0)
    return img_byte_arr