"""Antarmuka panorama BIOVA, dapat dipanggil dari halaman utama."""
import hashlib
import cv2 as cv
import numpy as np
import streamlit as st
try:
    from .image_stitching import stitch_images
except ImportError:
    from image_stitching import stitch_images


def render_stitching():
    st.caption('BIOVA NATURE EXPLORATION')
    st.title('Panorama Eksplorasi Alam')
    st.write('Satu tempat, banyak sudut pandang. Satukan fotomu dan jelajahi alam lebih luas!')
    st.caption('Ambil 2–3 foto dari satu titik. Putar kamera sedikit demi sedikit agar sebagian pemandangan tetap sama.')
    uploads = st.file_uploader('Unggah foto pemandangan (2–3 foto)', type=['jpg','jpeg','png'], accept_multiple_files=True, key='bv_upload')
    items = [(f.name, f.getvalue()) for f in uploads]
    signature = tuple((name, hashlib.sha256(data).hexdigest()) for name, data in items)
    if st.session_state.get('bv_signature') != signature:
        st.session_state.pop('bv_result', None)
        st.session_state['bv_signature'] = signature
    if not items:
        st.info('Unggah minimal dua foto untuk mulai membuat panorama.')
        return
    if len(items) not in (2,3):
        st.warning('Pilih tepat 2 atau 3 foto.')
        return
    st.subheader('01 · Foto pilihanmu')
    images = []
    for col, (name, data) in zip(st.columns(len(items)), items):
        with col:
            try:
                im = cv.imdecode(np.frombuffer(data, np.uint8), cv.IMREAD_COLOR)
            except cv.error:
                im = None
            images.append(im)
            if im is None:
                st.error('Foto tidak dapat dibaca.')
            else:
                st.image(im, channels='BGR', caption=f"Foto {items.index((name, data))+1}")
    if st.button('Gabungkan Foto', type='primary', disabled=any(im is None for im in images), key='bv_run'):
        st.session_state.pop('bv_result', None)
        try:
            with st.spinner('Menyatukan pemandangan...'):
                st.session_state['bv_result'] = stitch_images(images)
        except (ValueError, cv.error) as exc:
            st.warning('Foto belum bisa disatukan. Coba gunakan foto dari satu titik dengan bagian pemandangan yang sama lebih luas.')
            with st.expander('Detail teknis'):
                st.write(str(exc))
    pano = st.session_state.get('bv_result')
    if pano is not None:
        st.subheader('02 · Panorama hasil eksplorasimu')
        st.image(pano, channels='BGR')
        st.caption(f'{pano.shape[1]} × {pano.shape[0]} piksel')
        st.info('Panorama terbentuk. Periksa sambungan sebelum menyimpan. Tepi hitam dapat muncul karena penyesuaian sudut foto.')
        ok, buf = cv.imencode('.jpg', pano)
        if ok:
            st.download_button('Simpan Panorama', buf.tobytes(), 'result.jpg', 'image/jpeg', key='bv_download')
