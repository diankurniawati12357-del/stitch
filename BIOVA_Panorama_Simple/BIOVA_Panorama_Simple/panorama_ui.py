
"""Antarmuka Panorama Eksplorasi Alam BIOVA."""

import base64
import hashlib
import cv2 as cv
import numpy as np
import streamlit as st

try:
    from .image_stitching import stitch_images
except ImportError:
    from image_stitching import stitch_images


# ==========================================
# KOMPONEN DRAG AND DROP
# ==========================================

photo_sorter = st.components.v2.component(
    "biova_photo_sorter",

    html="""
    <div class="photo-grid"></div>
    <div class="drag-hint">
        Tarik foto untuk mengubah urutannya
    </div>
    """,

    css="""
    .photo-grid {
        display: flex;
        gap: 14px;
        width: 100%;
        box-sizing: border-box;
    }

    .photo-card {
        flex: 1;
        min-width: 0;
        background: #faf7eb;
        border: 1px solid #cbd8c0;
        border-radius: 16px;
        padding: 12px;
        cursor: grab;
        box-sizing: border-box;
        transition: opacity .15s;
    }

    .photo-card:active {
        cursor: grabbing;
    }

    .photo-card.dragging {
        opacity: .4;
    }

    .photo-card.drag-over {
        outline: 2px dashed #52835b;
        background: #e3edd8;
    }

    .position-label {
        font-size: 12px;
        font-weight: 700;
        color: #24563a;
        letter-spacing: 1px;
        margin-bottom: 10px;
        text-align: center;
    }

    .photo-card img {
        display: block;
        width: 100%;
        height: 200px;
        object-fit: contain;
        background: #ebe8dc;
        border-radius: 10px;
        pointer-events: none;
    }

    .photo-name {
        font-size: 12px;
        color: #55705b;
        text-align: center;
        margin-top: 10px;
    }

    .drag-hint {
        color: #71866b;
        font-size: 12px;
        text-align: center;
        padding: 12px;
    }

    @media (max-width: 600px) {
        .photo-grid {
            gap: 6px;
        }

        .photo-card {
            padding: 6px;
        }

        .photo-card img {
            height: 130px;
        }
    }
    """,

    js="""
    export default function(component) {

        const {
            data,
            parentElement,
            setStateValue
        } = component;

        const grid = parentElement.querySelector(
            '.photo-grid'
        );

        const photos = data.photos;

        let order = [...data.order];
        let dragged = null;

        const positions = photos.length === 2
            ? ['KIRI', 'KANAN']
            : ['KIRI', 'TENGAH', 'KANAN'];

        function render() {

            grid.replaceChildren();

            order.forEach((id, index) => {

                const photo = photos[id];

                const card = document.createElement(
                    'div'
                );

                card.className = 'photo-card';
                card.draggable = true;

                const label = document.createElement(
                    'div'
                );

                label.className = 'position-label';
                label.textContent =
                    '⠿ ' + positions[index];

                const img = document.createElement(
                    'img'
                );

                img.src = photo.src;
                img.draggable = false;

                const name = document.createElement(
                    'div'
                );

                name.className = 'photo-name';
                name.textContent = photo.name;

                card.append(label, img, name);

                card.addEventListener(
                    'dragstart',
                    event => {

                        dragged = id;

                        event.dataTransfer.setData(
                            'text/plain',
                            String(id)
                        );

                        card.classList.add(
                            'dragging'
                        );
                    }
                );

                card.addEventListener(
                    'dragover',
                    event => {

                        event.preventDefault();

                        card.classList.add(
                            'drag-over'
                        );
                    }
                );

                card.addEventListener(
                    'dragleave',
                    () => {

                        card.classList.remove(
                            'drag-over'
                        );
                    }
                );

                card.addEventListener(
                    'drop',
                    event => {

                        event.preventDefault();

                        if (
                            dragged === null ||
                            dragged === id
                        ) {
                            return;
                        }

                        const from =
                            order.indexOf(dragged);

                        const to =
                            order.indexOf(id);

                        order.splice(from, 1);

                        order.splice(to, 0, dragged);

                        render();

                        setStateValue(
                            'order',
                            [...order]
                        );
                    }
                );

                card.addEventListener(
                    'dragend',
                    () => {

                        dragged = null;

                        grid.querySelectorAll(
                            '.photo-card'
                        ).forEach(item => {

                            item.classList.remove(
                                'dragging',
                                'drag-over'
                            );
                        });
                    }
                );

                grid.appendChild(card);
            });
        }

        render();
    }
    """
)


# ==========================================
# FUNGSI PENDUKUNG
# ==========================================

def image_to_base64(image):

    h, w = image.shape[:2]

    scale = min(1, 450 / max(h, w))

    preview = cv.resize(
        image,
        (
            max(1, round(w * scale)),
            max(1, round(h * scale))
        )
    )

    ok, buffer = cv.imencode(
        ".jpg",
        preview
    )

    if not ok:
        raise ValueError(
            "Preview foto tidak dapat dibuat."
        )

    encoded = base64.b64encode(
        buffer.tobytes()
    ).decode("ascii")

    return "data:image/jpeg;base64," + encoded


def crop_panorama(image):

    mask = np.any(
        image > 0,
        axis=2
    ).astype(np.uint8)

    h, w = mask.shape

    heights = np.zeros(
        w,
        dtype=np.int32
    )

    best_area = 0
    best_rect = None

    for y in range(h):

        heights = np.where(
            mask[y] > 0,
            heights + 1,
            0
        )

        stack = []

        for x in range(w + 1):

            current = (
                int(heights[x])
                if x < w else 0
            )

            start = x

            while (
                stack
                and stack[-1][1] > current
            ):

                left, height = stack.pop()

                area = height * (x - left)

                if area > best_area:

                    best_area = area

                    best_rect = (
                        left,
                        y - height + 1,
                        x,
                        y + 1
                    )

                start = left

            if (
                not stack
                or stack[-1][1] < current
            ):

                stack.append(
                    (start, current)
                )

    if (
        best_rect is None
        or best_area < 0.35 * h * w
    ):
        return image

    x1, y1, x2, y2 = best_rect

    return image[y1:y2, x1:x2]


# ==========================================
# ANTARMUKA UTAMA
# ==========================================

def render_stitching():

    st.caption("BIOVA NATURE EXPLORATION")

    st.title("Panorama Eksplorasi Alam")

    st.write(
        "Satu tempat, banyak sudut pandang. "
        "Satukan fotomu dan jelajahi alam lebih luas!"
    )

    st.caption(
        "Ambil 2–3 foto dari satu lokasi "
        "dengan bagian pemandangan yang sama."
    )

    uploads = st.file_uploader(
        "Unggah foto pemandangan",
        type=["jpg", "jpeg", "png"],
        accept_multiple_files=True,
        key="bv_upload"
    )

    items = [
        (f.name, f.getvalue())
        for f in uploads
    ]

    signature = hashlib.sha256(
        repr([
            (
                name,
                hashlib.sha256(data).hexdigest()
            )
            for name, data in items
        ]).encode()
    ).hexdigest()

    if (
        st.session_state.get("bv_signature")
        != signature
    ):

        st.session_state["bv_signature"] = signature

        st.session_state["bv_order"] = list(
            range(len(items))
        )

        st.session_state.pop(
            "bv_result", None
        )

        st.session_state.pop(
            "bv_error", None
        )

    if not items:

        st.info(
            "Unggah minimal dua foto "
            "untuk memulai eksplorasi."
        )

        return

    if len(items) not in (2, 3):

        st.warning(
            "Pilih tepat dua atau tiga foto."
        )

        return

    images = []

    for name, data in items:

        try:

            im = cv.imdecode(
                np.frombuffer(data, np.uint8),
                cv.IMREAD_COLOR
            )

        except cv.error:

            im = None

        if im is None:

            st.error(
                f"Foto {name} tidak dapat dibaca."
            )

            return

        images.append(im)

    # ======================================
    # DRAG AND DROP FOTO
    # ======================================

    st.subheader("01 · Susun Fotomu")

    st.caption(
        "Tarik foto untuk mengatur urutan "
        "pemandangan dari kiri ke kanan."
    )

    photos = [
        {
            "name": f"Foto {i + 1}",
            "src": image_to_base64(im)
        }
        for i, im in enumerate(images)
    ]

    component = photo_sorter(
        data={
            "photos": photos,
            "order": st.session_state["bv_order"]
        },
        default={
            "order": st.session_state["bv_order"]
        },
        key=f"bv_sorter_{signature}",
        on_order_change=lambda: None
    )

    new_order = component.order

    if (
        new_order is not None
        and sorted(new_order)
        == list(range(len(images)))
        and new_order
        != st.session_state["bv_order"]
    ):

        st.session_state["bv_order"] = list(
            new_order
        )

        st.session_state.pop(
            "bv_result", None
        )

        st.session_state.pop(
            "bv_error", None
        )

    order = st.session_state["bv_order"]

    ordered_images = [
        images[i]
        for i in order
    ]

    st.caption(
        "Urutan: " + " → ".join(
            f"Foto {i + 1}"
            for i in order
        )
    )

    # ======================================
    # PROSES STITCHING
    # ======================================

    if st.button(
        "Gabungkan Foto",
        type="primary",
        width="stretch",
        key="bv_run"
    ):

        st.session_state.pop(
            "bv_result", None
        )

        st.session_state.pop(
            "bv_error", None
        )

        try:

            with st.spinner(
                "Menyatukan pemandangan..."
            ):

                pano = stitch_images(
                    ordered_images
                )

                st.session_state[
                    "bv_result"
                ] = pano

        except (ValueError, cv.error) as exc:

            st.session_state[
                "bv_error"
            ] = str(exc)

    # ======================================
    # ERROR
    # ======================================

    error = st.session_state.get(
        "bv_error"
    )

    if error:

        st.warning(
            "Foto belum bisa disatukan "
            "dengan baik. Pastikan foto "
            "saling terhubung."
        )

        with st.expander(
            "Detail teknis"
        ):

            st.code(error)

    # ======================================
    # HASIL PANORAMA
    # ======================================

    panorama = st.session_state.get(
        "bv_result"
    )

    if panorama is not None:

        st.divider()

        st.subheader(
            "02 · Panorama Hasil Eksplorasimu"
        )

        crop = st.checkbox(
            "Rapikan tepi panorama",
            value=True,
            key="bv_crop"
        )

        result = (
            crop_panorama(panorama)
            if crop else panorama
        )

        st.image(
            result,
            channels="BGR",
            width="stretch"
        )

        st.caption(
            f"Resolusi: "
            f"{result.shape[1]} × "
            f"{result.shape[0]} piksel"
        )

        ok, buffer = cv.imencode(
            ".jpg",
            result,
            [
                cv.IMWRITE_JPEG_QUALITY,
                95
            ]
        )

        if ok:

            st.download_button(
                "Simpan Panorama",
                data=buffer.tobytes(),
                file_name="BIOVA_Panorama.jpg",
                mime="image/jpeg",
                width="stretch",
                key="bv_download"
            )

    st.divider()

    st.caption(
        "BIOVA · Kenali Alam, Jelajahi Dunia."
    )
