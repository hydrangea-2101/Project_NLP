"""Pipeline sinh bộ Thẻ Tri thức Nguyên tử `data/knowledge_cards.json` qua Gemini API.

Đặc điểm thiết kế:
- Khung chương trình Toán THCS (GDPT 2018) gồm 56 kỹ năng:
  + Lớp 6–7 (16 kỹ năng nền tảng tiên quyết): 1 thẻ lý thuyết/công thức mỗi kỹ năng.
  + Lớp 8 (20 kỹ năng trọng tâm): 2 thẻ mỗi kỹ năng (1 thẻ lý thuyết/định lý/hằng đẳng thức
    + 1 thẻ ví dụ mẫu `worked_example`).
  + Lớp 9 (20 kỹ năng trọng tâm): 2 thẻ mỗi kỹ năng (1 thẻ lý thuyết/định lý/công thức
    + 1 thẻ ví dụ mẫu `worked_example`).
  → Tổng 96 Thẻ Tri thức Nguyên tử có độ phủ sâu, quan hệ `PREREQUISITE_OF` chuẩn sư phạm.
- Dùng Gemini Structured Output (`gemini-3.5-flash-lite`) sinh nội dung tiếng Việt tự nhiên,
  công thức chuẩn LaTeX `$...$`, có lưu checkpoint từng batch tại `.cache/knowledge_cards/`.
- Bộ hậu kiểm tự động: validate Pydantic `KnowledgeCardDataset`, kiểm tra trùng lặp,
  kiểm tra cân bằng dấu `$`, kiểm tra toàn vẹn tham chiếu tiên quyết, kiểm tra DAG không chu trình
  và thứ tự khối lớp (`grade(prereq) <= grade(target)`).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import networkx as nx
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.schemas import (  # noqa: E402
    CardType,
    DomainType,
    KnowledgeCard,
    KnowledgeCardDataset,
)


@dataclass(frozen=True)
class SkillSpec:
    skill_id: str
    topic_vi: str
    grade: int
    domain: DomainType
    primary_card_type: CardType
    curriculum_ref: str
    prerequisites: tuple[str, ...]
    include_worked_example: bool = True


# ---------------------------------------------------------------------------
# Khung chương trình Toán THCS (GDPT 2018) — 56 kỹ năng chuẩn snake_case
# ---------------------------------------------------------------------------
CURRICULUM_BLUEPRINT: list[SkillSpec] = [
    # ===================== LỚP 6–7: NỀN TẢNG TIÊN QUYẾT (16) =====================
    SkillSpec(
        skill_id="number.integer_operations",
        topic_vi="Phép tính với số nguyên và quy tắc dấu ngoặc, chuyển vế",
        grade=6,
        domain="number",
        primary_card_type="formula",
        curriculum_ref="Toán 6 - Tập 1 - Chương III: Số nguyên (GDPT 2018)",
        prerequisites=(),
        include_worked_example=False,
    ),
    SkillSpec(
        skill_id="number.fraction_operations",
        topic_vi="Phân số, rút gọn, quy đồng mẫu và bốn phép tính phân số",
        grade=6,
        domain="number",
        primary_card_type="formula",
        curriculum_ref="Toán 6 - Tập 2 - Chương VI: Phân số (GDPT 2018)",
        prerequisites=("number.integer_operations", "number.divisibility_gcd_lcm"),
        include_worked_example=False,
    ),
    SkillSpec(
        skill_id="number.power_rules",
        topic_vi="Lũy thừa với số mũ tự nhiên và quy tắc nhân, chia hai lũy thừa cùng cơ số",
        grade=6,
        domain="number",
        primary_card_type="formula",
        curriculum_ref="Toán 6 - Tập 1 - Chương I: Số tự nhiên (GDPT 2018)",
        prerequisites=(),
        include_worked_example=False,
    ),
    SkillSpec(
        skill_id="number.divisibility_gcd_lcm",
        topic_vi="Tính chất chia hết, ước chung lớn nhất (ƯCLN) và bội chung nhỏ nhất (BCNN)",
        grade=6,
        domain="number",
        primary_card_type="definition",
        curriculum_ref="Toán 6 - Tập 1 - Chương II: Tính chia hết trong tập hợp các số tự nhiên (GDPT 2018)",
        prerequisites=(),
        include_worked_example=False,
    ),
    SkillSpec(
        skill_id="number.rational_numbers",
        topic_vi="Số hữu tỉ, thứ tự thực hiện phép tính và lũy thừa của số hữu tỉ",
        grade=7,
        domain="number",
        primary_card_type="formula",
        curriculum_ref="Toán 7 - Tập 1 - Chương I: Số hữu tỉ (GDPT 2018)",
        prerequisites=("number.fraction_operations", "number.power_rules"),
        include_worked_example=False,
    ),
    SkillSpec(
        skill_id="number.real_numbers_sqrt_intro",
        topic_vi="Số vô tỉ, căn bậc hai số học và tập hợp số thực",
        grade=7,
        domain="number",
        primary_card_type="definition",
        curriculum_ref="Toán 7 - Tập 1 - Chương II: Số thực (GDPT 2018)",
        prerequisites=("number.rational_numbers",),
        include_worked_example=False,
    ),
    SkillSpec(
        skill_id="algebra.ratio_proportion",
        topic_vi="Tỉ lệ thức và tính chất của dãy tỉ số bằng nhau",
        grade=7,
        domain="algebra",
        primary_card_type="theorem",
        curriculum_ref="Toán 7 - Tập 2 - Chương VI: Tỉ lệ thức và đại lượng tỉ lệ (GDPT 2018)",
        prerequisites=("number.rational_numbers",),
        include_worked_example=False,
    ),
    SkillSpec(
        skill_id="algebra.algebraic_expressions",
        topic_vi="Biểu thức đại số và cách tính giá trị của biểu thức đại số",
        grade=7,
        domain="algebra",
        primary_card_type="definition",
        curriculum_ref="Toán 7 - Tập 2 - Chương VII: Biểu thức đại số và đa thức một biến (GDPT 2018)",
        prerequisites=("number.rational_numbers",),
        include_worked_example=False,
    ),
    SkillSpec(
        skill_id="algebra.single_var_polynomial",
        topic_vi="Đa thức một biến: thu gọn, bậc, cộng, trừ và nhân đa thức một biến",
        grade=7,
        domain="algebra",
        primary_card_type="formula",
        curriculum_ref="Toán 7 - Tập 2 - Chương VII: Biểu thức đại số và đa thức một biến (GDPT 2018)",
        prerequisites=("algebra.algebraic_expressions", "number.power_rules"),
        include_worked_example=False,
    ),
    SkillSpec(
        skill_id="functions.coordinate_plane_intro",
        topic_vi="Đại lượng tỉ lệ thuận, tỉ lệ nghịch và hệ trục tọa độ Oxy cơ bản",
        grade=7,
        domain="functions",
        primary_card_type="definition",
        curriculum_ref="Toán 7 - Tập 2 - Chương VI: Đại lượng tỉ lệ (GDPT 2018)",
        prerequisites=("algebra.ratio_proportion",),
        include_worked_example=False,
    ),
    SkillSpec(
        skill_id="geometry.angles_parallel_lines",
        topic_vi="Góc đối đỉnh, góc so le trong, góc đồng vị và dấu hiệu nhận biết hai đường thẳng song song",
        grade=7,
        domain="geometry",
        primary_card_type="theorem",
        curriculum_ref="Toán 7 - Tập 1 - Chương III: Góc và đường thẳng song song (GDPT 2018)",
        prerequisites=(),
        include_worked_example=False,
    ),
    SkillSpec(
        skill_id="geometry.triangle_angle_sum",
        topic_vi="Định lý tổng ba góc trong một tam giác và tính chất góc ngoài của tam giác",
        grade=7,
        domain="geometry",
        primary_card_type="theorem",
        curriculum_ref="Toán 7 - Tập 1 - Chương IV: Tam giác bằng nhau (GDPT 2018)",
        prerequisites=("geometry.angles_parallel_lines",),
        include_worked_example=False,
    ),
    SkillSpec(
        skill_id="geometry.triangle_congruence",
        topic_vi="Ba trường hợp bằng nhau của hai tam giác (c.c.c, c.g.c, g.c.g)",
        grade=7,
        domain="geometry",
        primary_card_type="theorem",
        curriculum_ref="Toán 7 - Tập 1 - Chương IV: Tam giác bằng nhau (GDPT 2018)",
        prerequisites=("geometry.triangle_angle_sum",),
        include_worked_example=False,
    ),
    SkillSpec(
        skill_id="geometry.right_triangle_congruence",
        topic_vi="Các trường hợp bằng nhau của hai tam giác vuông (cạnh huyền - góc nhọn, cạnh huyền - cạnh góc vuông)",
        grade=7,
        domain="geometry",
        primary_card_type="theorem",
        curriculum_ref="Toán 7 - Tập 1 - Chương IV: Tam giác bằng nhau (GDPT 2018)",
        prerequisites=("geometry.triangle_congruence",),
        include_worked_example=False,
    ),
    SkillSpec(
        skill_id="geometry.isosceles_equilateral_triangle",
        topic_vi="Tam giác cân, tam giác đều và tính chất đường trung trực của đoạn thẳng",
        grade=7,
        domain="geometry",
        primary_card_type="theorem",
        curriculum_ref="Toán 7 - Tập 1 - Chương IV: Tam giác bằng nhau (GDPT 2018)",
        prerequisites=("geometry.triangle_congruence",),
        include_worked_example=False,
    ),
    SkillSpec(
        skill_id="geometry.triangle_inequality_lines",
        topic_vi="Quan hệ giữa góc và cạnh đối diện, bất đẳng thức tam giác và các đường đồng quy",
        grade=7,
        domain="geometry",
        primary_card_type="theorem",
        curriculum_ref="Toán 7 - Tập 2 - Chương IX: Quan hệ giữa các yếu tố trong một tam giác (GDPT 2018)",
        prerequisites=("geometry.triangle_angle_sum", "geometry.isosceles_equilateral_triangle"),
        include_worked_example=False,
    ),
    # ===================== LỚP 8: TRỌNG TÂM 1 (20) =====================
    SkillSpec(
        skill_id="algebra.multivar_polynomial",
        topic_vi="Đơn thức, đa thức nhiều biến và các phép cộng, trừ, nhân, chia đa thức cho đơn thức",
        grade=8,
        domain="algebra",
        primary_card_type="formula",
        curriculum_ref="Toán 8 - Tập 1 - Chương I: Đa thức (GDPT 2018)",
        prerequisites=("algebra.single_var_polynomial",),
    ),
    SkillSpec(
        skill_id="algebra.identities_squares",
        topic_vi="Hằng đẳng thức bình phương của một tổng, bình phương của một hiệu và hiệu hai bình phương",
        grade=8,
        domain="algebra",
        primary_card_type="identity",
        curriculum_ref="Toán 8 - Tập 1 - Chương II: Hằng đẳng thức đáng nhớ và ứng dụng (GDPT 2018)",
        prerequisites=("algebra.multivar_polynomial",),
    ),
    SkillSpec(
        skill_id="algebra.identities_cubes",
        topic_vi="Hằng đẳng thức lập phương của một tổng, lập phương của một hiệu và tổng, hiệu hai lập phương",
        grade=8,
        domain="algebra",
        primary_card_type="identity",
        curriculum_ref="Toán 8 - Tập 1 - Chương II: Hằng đẳng thức đáng nhớ và ứng dụng (GDPT 2018)",
        prerequisites=("algebra.identities_squares",),
    ),
    SkillSpec(
        skill_id="algebra.factoring_common_factor",
        topic_vi="Phân tích đa thức thành nhân tử bằng phương pháp đặt nhân tử chung và nhóm hạng tử",
        grade=8,
        domain="algebra",
        primary_card_type="formula",
        curriculum_ref="Toán 8 - Tập 1 - Chương II: Hằng đẳng thức đáng nhớ và ứng dụng (GDPT 2018)",
        prerequisites=("algebra.multivar_polynomial", "number.divisibility_gcd_lcm"),
    ),
    SkillSpec(
        skill_id="algebra.factoring_polynomials",
        topic_vi="Phân tích đa thức thành nhân tử bằng hằng đẳng thức và phối hợp nhiều phương pháp",
        grade=8,
        domain="algebra",
        primary_card_type="formula",
        curriculum_ref="Toán 8 - Tập 1 - Chương II: Hằng đẳng thức đáng nhớ và ứng dụng (GDPT 2018)",
        prerequisites=(
            "algebra.factoring_common_factor",
            "algebra.identities_squares",
            "algebra.identities_cubes",
        ),
    ),
    SkillSpec(
        skill_id="algebra.rational_expressions",
        topic_vi="Phân thức đại số, điều kiện xác định, tính chất cơ bản và rút gọn phân thức",
        grade=8,
        domain="algebra",
        primary_card_type="definition",
        curriculum_ref="Toán 8 - Tập 2 - Chương VI: Phân thức đại số (GDPT 2018)",
        prerequisites=("algebra.factoring_polynomials", "number.fraction_operations"),
    ),
    SkillSpec(
        skill_id="algebra.rational_operations",
        topic_vi="Phép cộng, trừ, nhân, chia phân thức đại số và quy đồng mẫu thức nhiều phân thức",
        grade=8,
        domain="algebra",
        primary_card_type="formula",
        curriculum_ref="Toán 8 - Tập 2 - Chương VI: Phân thức đại số (GDPT 2018)",
        prerequisites=("algebra.rational_expressions",),
    ),
    SkillSpec(
        skill_id="algebra.linear_eq_basic",
        topic_vi="Phương trình bậc nhất một ẩn ax + b = 0 (a khác 0) và hai quy tắc biến đổi tương đương",
        grade=8,
        domain="algebra",
        primary_card_type="definition",
        curriculum_ref="Toán 8 - Tập 2 - Chương VII: Phương trình bậc nhất và hàm số bậc nhất (GDPT 2018)",
        prerequisites=("algebra.single_var_polynomial", "number.rational_numbers"),
    ),
    SkillSpec(
        skill_id="algebra.linear_eq_brackets",
        topic_vi="Giải phương trình bậc nhất một ẩn có dấu ngoặc và khử mẫu số",
        grade=8,
        domain="algebra",
        primary_card_type="formula",
        curriculum_ref="Toán 8 - Tập 2 - Chương VII: Phương trình bậc nhất và hàm số bậc nhất (GDPT 2018)",
        prerequisites=("algebra.linear_eq_basic", "number.integer_operations"),
    ),
    SkillSpec(
        skill_id="algebra.linear_eq_word_problems",
        topic_vi="Giải bài toán thực tế bằng cách lập phương trình bậc nhất một ẩn",
        grade=8,
        domain="algebra",
        primary_card_type="formula",
        curriculum_ref="Toán 8 - Tập 2 - Chương VII: Phương trình bậc nhất và hàm số bậc nhất (GDPT 2018)",
        prerequisites=("algebra.linear_eq_brackets",),
    ),
    SkillSpec(
        skill_id="functions.linear_function",
        topic_vi="Khái niệm hàm số, tọa độ điểm trên mặt phẳng Oxy và hàm số bậc nhất y = ax + b",
        grade=8,
        domain="functions",
        primary_card_type="definition",
        curriculum_ref="Toán 8 - Tập 2 - Chương VII: Phương trình bậc nhất và hàm số bậc nhất (GDPT 2018)",
        prerequisites=("functions.coordinate_plane_intro", "algebra.linear_eq_basic"),
    ),
    SkillSpec(
        skill_id="functions.linear_graph_slope",
        topic_vi="Đồ thị hàm số bậc nhất y = ax + b, hệ số góc và vị trí tương đối của hai đường thẳng",
        grade=8,
        domain="functions",
        primary_card_type="theorem",
        curriculum_ref="Toán 8 - Tập 2 - Chương VII: Phương trình bậc nhất và hàm số bậc nhất (GDPT 2018)",
        prerequisites=("functions.linear_function",),
    ),
    SkillSpec(
        skill_id="geometry.pythagorean_theorem",
        topic_vi="Định lý Pythagore thuận và định lý Pythagore đảo trong tam giác vuông",
        grade=8,
        domain="geometry",
        primary_card_type="theorem",
        curriculum_ref="Toán 8 - Tập 2 - Chương IX: Tam giác đồng dạng (GDPT 2018)",
        prerequisites=("geometry.right_triangle_congruence", "number.real_numbers_sqrt_intro"),
    ),
    SkillSpec(
        skill_id="geometry.quadrilaterals_angle_sum",
        topic_vi="Khái niệm tứ giác lồi và định lý tổng bốn góc trong một tứ giác bằng 360 độ",
        grade=8,
        domain="geometry",
        primary_card_type="theorem",
        curriculum_ref="Toán 8 - Tập 1 - Chương III: Tứ giác (GDPT 2018)",
        prerequisites=("geometry.triangle_angle_sum",),
    ),
    SkillSpec(
        skill_id="geometry.trapezoid_parallelogram",
        topic_vi="Hình thang cân và hình bình hành: định nghĩa, tính chất và dấu hiệu nhận biết",
        grade=8,
        domain="geometry",
        primary_card_type="theorem",
        curriculum_ref="Toán 8 - Tập 1 - Chương III: Tứ giác (GDPT 2018)",
        prerequisites=(
            "geometry.quadrilaterals_angle_sum",
            "geometry.angles_parallel_lines",
            "geometry.triangle_congruence",
        ),
    ),
    SkillSpec(
        skill_id="geometry.rectangle_rhombus_square",
        topic_vi="Hình chữ nhật, hình thoi và hình vuông: tính chất đường chéo và dấu hiệu nhận biết",
        grade=8,
        domain="geometry",
        primary_card_type="theorem",
        curriculum_ref="Toán 8 - Tập 1 - Chương III: Tứ giác (GDPT 2018)",
        prerequisites=("geometry.trapezoid_parallelogram", "geometry.right_triangle_congruence"),
    ),
    SkillSpec(
        skill_id="geometry.thales_theorem",
        topic_vi="Đoạn thẳng tỉ lệ, định lý Thalès thuận, đảo và hệ quả định lý Thalès trong tam giác",
        grade=8,
        domain="geometry",
        primary_card_type="theorem",
        curriculum_ref="Toán 8 - Tập 1 - Chương IV: Định lý Thalès (GDPT 2018)",
        prerequisites=("algebra.ratio_proportion", "geometry.angles_parallel_lines"),
    ),
    SkillSpec(
        skill_id="geometry.triangle_midsegment_bisector",
        topic_vi="Đường trung bình của tam giác và tính chất đường phân giác của tam giác",
        grade=8,
        domain="geometry",
        primary_card_type="theorem",
        curriculum_ref="Toán 8 - Tập 1 - Chương IV: Định lý Thalès (GDPT 2018)",
        prerequisites=("geometry.thales_theorem", "geometry.triangle_congruence"),
    ),
    SkillSpec(
        skill_id="geometry.triangle_similarity",
        topic_vi="Định nghĩa và ba trường hợp đồng dạng của hai tam giác (c.c.c, c.g.c, g.g)",
        grade=8,
        domain="geometry",
        primary_card_type="theorem",
        curriculum_ref="Toán 8 - Tập 2 - Chương IX: Tam giác đồng dạng (GDPT 2018)",
        prerequisites=("geometry.thales_theorem", "geometry.triangle_congruence"),
    ),
    SkillSpec(
        skill_id="geometry.right_triangle_similarity",
        topic_vi="Các trường hợp đồng dạng của hai tam giác vuông và tỉ số đường cao, chu vi, diện tích",
        grade=8,
        domain="geometry",
        primary_card_type="theorem",
        curriculum_ref="Toán 8 - Tập 2 - Chương IX: Tam giác đồng dạng (GDPT 2018)",
        prerequisites=("geometry.triangle_similarity", "geometry.pythagorean_theorem"),
    ),
    # ===================== LỚP 9: TRỌNG TÂM 2 (20) =====================
    SkillSpec(
        skill_id="algebra.linear_system_two_vars",
        topic_vi="Phương trình bậc nhất hai ẩn và khái niệm hệ hai phương trình bậc nhất hai ẩn",
        grade=9,
        domain="algebra",
        primary_card_type="definition",
        curriculum_ref="Toán 9 - Tập 1 - Chương I: Phương trình và hệ hai phương trình bậc nhất hai ẩn (GDPT 2018)",
        prerequisites=("algebra.linear_eq_brackets", "functions.linear_graph_slope"),
    ),
    SkillSpec(
        skill_id="algebra.linear_system_methods",
        topic_vi="Giải hệ hai phương trình bậc nhất hai ẩn bằng phương pháp thế và cộng đại số",
        grade=9,
        domain="algebra",
        primary_card_type="formula",
        curriculum_ref="Toán 9 - Tập 1 - Chương I: Phương trình và hệ hai phương trình bậc nhất hai ẩn (GDPT 2018)",
        prerequisites=("algebra.linear_system_two_vars",),
    ),
    SkillSpec(
        skill_id="algebra.linear_system_word_problems",
        topic_vi="Giải bài toán thực tế bằng cách lập hệ hai phương trình bậc nhất hai ẩn",
        grade=9,
        domain="algebra",
        primary_card_type="formula",
        curriculum_ref="Toán 9 - Tập 1 - Chương I: Phương trình và hệ hai phương trình bậc nhất hai ẩn (GDPT 2018)",
        prerequisites=("algebra.linear_system_methods", "algebra.linear_eq_word_problems"),
    ),
    SkillSpec(
        skill_id="algebra.product_and_fractional_eq",
        topic_vi="Phương trình tích và phương trình chứa ẩn ở mẫu quy về phương trình bậc nhất",
        grade=9,
        domain="algebra",
        primary_card_type="formula",
        curriculum_ref="Toán 9 - Tập 1 - Chương II: Phương trình và bất phương trình bậc nhất một ẩn (GDPT 2018)",
        prerequisites=(
            "algebra.factoring_polynomials",
            "algebra.rational_operations",
            "algebra.linear_eq_brackets",
        ),
    ),
    SkillSpec(
        skill_id="algebra.linear_inequality",
        topic_vi="Bất đẳng thức, liên hệ thứ tự phép cộng/nhân và giải bất phương trình bậc nhất một ẩn",
        grade=9,
        domain="algebra",
        primary_card_type="theorem",
        curriculum_ref="Toán 9 - Tập 1 - Chương II: Phương trình và bất phương trình bậc nhất một ẩn (GDPT 2018)",
        prerequisites=("algebra.linear_eq_brackets", "number.rational_numbers"),
    ),
    SkillSpec(
        skill_id="algebra.square_root_rules",
        topic_vi="Căn thức bậc hai, điều kiện xác định và hằng đẳng thức căn bậc hai của A bình phương",
        grade=9,
        domain="algebra",
        primary_card_type="identity",
        curriculum_ref="Toán 9 - Tập 1 - Chương III: Căn bậc hai và căn bậc ba (GDPT 2018)",
        prerequisites=(
            "number.real_numbers_sqrt_intro",
            "algebra.identities_squares",
            "algebra.linear_inequality",
        ),
    ),
    SkillSpec(
        skill_id="algebra.square_root_transform",
        topic_vi="Khai phương một tích, thương; đưa thừa số ra/vào dấu căn, trục căn thức ở mẫu và rút gọn căn thức",
        grade=9,
        domain="algebra",
        primary_card_type="formula",
        curriculum_ref="Toán 9 - Tập 1 - Chương III: Căn bậc hai và căn bậc ba (GDPT 2018)",
        prerequisites=("algebra.square_root_rules", "algebra.rational_operations"),
    ),
    SkillSpec(
        skill_id="algebra.cube_root",
        topic_vi="Khái niệm căn bậc ba, căn thức bậc ba và phép tính với căn bậc ba",
        grade=9,
        domain="algebra",
        primary_card_type="definition",
        curriculum_ref="Toán 9 - Tập 1 - Chương III: Căn bậc hai và căn bậc ba (GDPT 2018)",
        prerequisites=("algebra.square_root_rules", "algebra.identities_cubes"),
    ),
    SkillSpec(
        skill_id="functions.quadratic_function",
        topic_vi="Hàm số bậc hai y = ax^2 (a khác 0), tính chất biến thiên và đồ thị Parabol",
        grade=9,
        domain="functions",
        primary_card_type="definition",
        curriculum_ref="Toán 9 - Tập 2 - Chương VI: Hàm số $y = ax^2$ và phương trình bậc hai một ẩn (GDPT 2018)",
        prerequisites=("functions.linear_graph_slope", "number.power_rules"),
    ),
    SkillSpec(
        skill_id="algebra.quadratic_formula",
        topic_vi="Phương trình bậc hai một ẩn ax^2 + bx + c = 0 và công thức nghiệm Delta, công thức nghiệm thu gọn Delta'",
        grade=9,
        domain="algebra",
        primary_card_type="formula",
        curriculum_ref="Toán 9 - Tập 2 - Chương VI: Hàm số $y = ax^2$ và phương trình bậc hai một ẩn (GDPT 2018)",
        prerequisites=(
            "algebra.square_root_transform",
            "algebra.factoring_polynomials",
            "functions.quadratic_function",
        ),
    ),
    SkillSpec(
        skill_id="algebra.vieta_formulas",
        topic_vi="Định lý Vi-ét thuận, định lý Vi-ét đảo và ứng dụng tính nhẩm nghiệm, tìm hai số biết tổng và tích",
        grade=9,
        domain="algebra",
        primary_card_type="theorem",
        curriculum_ref="Toán 9 - Tập 2 - Chương VI: Hàm số $y = ax^2$ và phương trình bậc hai một ẩn (GDPT 2018)",
        prerequisites=("algebra.quadratic_formula",),
    ),
    SkillSpec(
        skill_id="algebra.quadratic_word_problems",
        topic_vi="Giải bài toán thực tế bằng cách lập phương trình bậc hai một ẩn",
        grade=9,
        domain="algebra",
        primary_card_type="formula",
        curriculum_ref="Toán 9 - Tập 2 - Chương VI: Hàm số $y = ax^2$ và phương trình bậc hai một ẩn (GDPT 2018)",
        prerequisites=(
            "algebra.quadratic_formula",
            "algebra.vieta_formulas",
            "algebra.linear_eq_word_problems",
        ),
    ),
    SkillSpec(
        skill_id="geometry.trig_ratios_acute_angle",
        topic_vi="Tỉ số lượng giác của góc nhọn (sin, cos, tan, cot), hai góc phụ nhau và góc đặc biệt 30, 45, 60 độ",
        grade=9,
        domain="geometry",
        primary_card_type="definition",
        curriculum_ref="Toán 9 - Tập 1 - Chương IV: Hệ thức lượng trong tam giác vuông (GDPT 2018)",
        prerequisites=("geometry.right_triangle_similarity", "geometry.pythagorean_theorem"),
    ),
    SkillSpec(
        skill_id="geometry.right_triangle_solving",
        topic_vi="Hệ thức giữa cạnh và góc trong tam giác vuông và bài toán giải tam giác vuông",
        grade=9,
        domain="geometry",
        primary_card_type="formula",
        curriculum_ref="Toán 9 - Tập 1 - Chương IV: Hệ thức lượng trong tam giác vuông (GDPT 2018)",
        prerequisites=("geometry.trig_ratios_acute_angle",),
    ),
    SkillSpec(
        skill_id="geometry.circle_chords_symmetry",
        topic_vi="Đường tròn, tâm đối xứng, trục đối xứng và quan hệ độ dài đường kính với dây cung",
        grade=9,
        domain="geometry",
        primary_card_type="theorem",
        curriculum_ref="Toán 9 - Tập 1 - Chương V: Đường tròn (GDPT 2018)",
        prerequisites=("geometry.isosceles_equilateral_triangle", "geometry.pythagorean_theorem"),
    ),
    SkillSpec(
        skill_id="geometry.circle_tangent_positions",
        topic_vi="Vị trí tương đối của đường thẳng và đường tròn; tính chất tiếp tuyến và hai tiếp tuyến cắt nhau",
        grade=9,
        domain="geometry",
        primary_card_type="theorem",
        curriculum_ref="Toán 9 - Tập 1 - Chương V: Đường tròn (GDPT 2018)",
        prerequisites=("geometry.circle_chords_symmetry", "geometry.right_triangle_congruence"),
    ),
    SkillSpec(
        skill_id="geometry.central_inscribed_angles",
        topic_vi="Góc ở tâm, số đo cung, góc nội tiếp, độ dài cung tròn và diện tích hình quạt tròn",
        grade=9,
        domain="geometry",
        primary_card_type="theorem",
        curriculum_ref="Toán 9 - Tập 1 - Chương V: Đường tròn (GDPT 2018)",
        prerequisites=("geometry.circle_chords_symmetry", "geometry.triangle_angle_sum"),
    ),
    SkillSpec(
        skill_id="geometry.inscribed_quadrilateral",
        topic_vi="Đường tròn ngoại tiếp, nội tiếp tam giác và tứ giác nội tiếp đường tròn",
        grade=9,
        domain="geometry",
        primary_card_type="theorem",
        curriculum_ref="Toán 9 - Tập 2 - Chương IX: Đường tròn ngoại tiếp và đường tròn nội tiếp (GDPT 2018)",
        prerequisites=(
            "geometry.central_inscribed_angles",
            "geometry.quadrilaterals_angle_sum",
            "geometry.triangle_inequality_lines",
        ),
    ),
    SkillSpec(
        skill_id="geometry.regular_polygons_rotation",
        topic_vi="Đa giác đều và phép quay giữ nguyên đa giác đều",
        grade=9,
        domain="geometry",
        primary_card_type="definition",
        curriculum_ref="Toán 9 - Tập 2 - Chương IX: Đường tròn ngoại tiếp và đường tròn nội tiếp (GDPT 2018)",
        prerequisites=("geometry.inscribed_quadrilateral",),
    ),
    SkillSpec(
        skill_id="geometry.solid_cylinder_cone_sphere",
        topic_vi="Hình trụ, hình nón và hình cầu: công thức diện tích xung quanh và thể tích",
        grade=9,
        domain="geometry",
        primary_card_type="formula",
        curriculum_ref="Toán 9 - Tập 2 - Chương X: Một số hình khối trong thực tiễn (GDPT 2018)",
        prerequisites=("geometry.circle_chords_symmetry", "geometry.pythagorean_theorem"),
    ),
]


# ---------------------------------------------------------------------------
# Schema rút gọn cho Structured Output từ Gemini API
# ---------------------------------------------------------------------------
class GeneratedCardSlot(BaseModel):
    chunk_id: str = Field(..., description="Giữ nguyên chính xác chunk_id được yêu cầu.")
    title: str = Field(..., description="Tiêu đề tiếng Việt ngắn gọn, rõ ràng của thẻ.")
    content: str = Field(
        ...,
        description=(
            "Nội dung chi tiết 3-6 câu bằng tiếng Việt tự nhiên, công thức toán đặt trong `$...$`. "
            "Nếu là worked_example phải có đề bài thực tế/hợp lý và lời giải từng bước rõ ràng."
        ),
    )
    summary: str = Field(
        ...,
        description="Tóm tắt cô đọng 1-2 câu bằng tiếng Việt (công thức đặt trong `$...$`).",
    )
    keywords: list[str] = Field(
        ...,
        description="5-8 từ khóa/thuật ngữ tiếng Việt thường gặp khi học sinh hỏi về chủ đề này.",
    )


class BatchGeneratedCards(BaseModel):
    items: list[GeneratedCardSlot]


@dataclass(frozen=True)
class PlannedSlot:
    chunk_id: str
    spec: SkillSpec
    card_type: CardType


def build_planned_slots() -> list[PlannedSlot]:
    """Tạo danh sách 96 slot thẻ nguyên tử từ khung chương trình 56 kỹ năng."""
    slots: list[PlannedSlot] = []
    for spec in CURRICULUM_BLUEPRINT:
        base_id = f"kc_{spec.skill_id.replace('.', '_')}"
        slots.append(
            PlannedSlot(
                chunk_id=f"{base_id}_01",
                spec=spec,
                card_type=spec.primary_card_type,
            )
        )
        if spec.include_worked_example:
            slots.append(
                PlannedSlot(
                    chunk_id=f"{base_id}_02",
                    spec=spec,
                    card_type="worked_example",
                )
            )
    return slots


def build_batch_prompt(batch_slots: list[PlannedSlot]) -> str:
    """Xây dựng prompt tuân thủ nghiêm ngặt Hiến pháp Điều khoản I & II."""
    lines = [
        "Bạn là chuyên gia sư phạm Toán THCS theo Chương trình GDPT 2018 của Việt Nam.",
        "Hãy biên soạn nội dung cho các Thẻ Tri thức Nguyên tử dưới đây để phục vụ hệ thống Hybrid Graph-RAG hỗ trợ học sinh học Toán.",
        "",
        "QUY TẮC BẮT BUỘC (Hiến pháp Dữ liệu Điều khoản I & II):",
        "1. Văn phong tiếng Việt tự nhiên, chuẩn thuật ngữ SGK Toán THCS (GDPT 2018: Kết nối tri thức / Chân trời sáng tạo / Cánh diều).",
        "2. MỌI công thức, ký hiệu toán học phải đặt đúng trong cặp dấu `$...$` (inline LaTeX). Tuyệt đối không để thiếu dấu đóng `$`, không dùng `$$` lồng nhau, không dùng lệnh LaTeX không chuẩn.",
        "3. Đối với thẻ lý thuyết (`definition`, `theorem`, `identity`, `formula`): trình bày chính xác định nghĩa/định lý/công thức, điều kiện áp dụng và lưu ý lỗi sai thường gặp của học sinh.",
        "4. Đối với thẻ ví dụ mẫu (`worked_example`): ra một bài tập ngắn tiêu biểu (các đại lượng thực tế phải dương/nguyên dương hợp lý), trình bày lời giải từng bước mạch lạc bằng LaTeX và nêu rõ kết luận.",
        "5. Giữ nguyên chính xác từng `chunk_id` được yêu cầu, trả về đủ số lượng thẻ.",
        "",
        "DANH SÁCH THẺ CẦN BIÊN SOẠN:",
    ]
    for slot in batch_slots:
        prereq_str = ", ".join(slot.spec.prerequisites) if slot.spec.prerequisites else "Không có (nền tảng gốc)"
        lines.append(
            f"- chunk_id: {slot.chunk_id} | skill_id: {slot.spec.skill_id} | "
            f"Lớp {slot.spec.grade} | card_type: {slot.card_type} | "
            f"Chủ đề: {slot.spec.topic_vi} | Tiên quyết: {prereq_str}"
        )
    return "\n".join(lines)


BACKTICK_LATEX_RE = re.compile(r"`(\$[^`]+\$)`")
BACKTICK_MATH_RE = re.compile(r"`([^`$]+)`")


def _sanitize_text(text: str) -> str:
    """Chuẩn hóa công thức bị bọc backtick (`$...$` hoặc `expr`) về chuẩn `$...$`."""
    cleaned = BACKTICK_LATEX_RE.sub(r"\1", text)
    cleaned = BACKTICK_MATH_RE.sub(r"$\1$", cleaned)
    return cleaned.strip()


def generate_batch_with_cache(
    client: genai.Client,
    model_name: str,
    batch_idx: int,
    batch_slots: list[PlannedSlot],
    cache_dir: Path,
    force: bool = False,
    max_retries: int = 3,
) -> list[KnowledgeCard]:
    """Sinh 1 batch thẻ qua Gemini API, có checkpoint cache và retry tự động."""
    cache_file = cache_dir / f"batch_{batch_idx:02d}.json"
    expected_ids = [s.chunk_id for s in batch_slots]
    slot_map = {s.chunk_id: s for s in batch_slots}

    if cache_file.exists() and not force:
        cached = json.loads(cache_file.read_text(encoding="utf-8"))
        cards = []
        for item in cached:
            item["title"] = _sanitize_text(item["title"])
            item["content"] = _sanitize_text(item["content"])
            item["summary"] = _sanitize_text(item["summary"])
            cards.append(KnowledgeCard(**item))
        if [c.chunk_id for c in cards] == expected_ids:
            print(f"[CACHE] Batch {batch_idx:02d}: tải {len(cards)} thẻ từ {cache_file.name}")
            return cards

    prompt = build_batch_prompt(batch_slots)
    last_error: Exception | None = None

    for attempt in range(1, max_retries + 1):
        try:
            print(
                f"[GEMINI] Batch {batch_idx:02d} ({len(batch_slots)} thẻ) — lần thử {attempt}/{max_retries}..."
            )
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=BatchGeneratedCards,
                    temperature=0.2,
                ),
            )
            parsed = BatchGeneratedCards.model_validate_json(response.text)
            by_id = {item.chunk_id: item for item in parsed.items}

            missing = [cid for cid in expected_ids if cid not in by_id]
            if missing:
                raise ValueError(f"Thiếu chunk_id trong phản hồi Gemini: {missing}")

            validated_cards: list[KnowledgeCard] = []
            for cid in expected_ids:
                slot = slot_map[cid]
                gen = by_id[cid]
                card = KnowledgeCard(
                    chunk_id=slot.chunk_id,
                    skill_id=slot.spec.skill_id,
                    title=_sanitize_text(gen.title),
                    grade=slot.spec.grade,
                    domain=slot.spec.domain,
                    card_type=slot.card_type,
                    content=_sanitize_text(gen.content),
                    summary=_sanitize_text(gen.summary),
                    curriculum_ref=slot.spec.curriculum_ref,
                    prerequisites=list(slot.spec.prerequisites),
                    keywords=[kw.strip() for kw in gen.keywords if kw.strip()],
                )
                validated_cards.append(card)

            cache_dir.mkdir(parents=True, exist_ok=True)
            cache_file.write_text(
                json.dumps(
                    [c.model_dump() for c in validated_cards],
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            print(f"[OK] Batch {batch_idx:02d}: đã xác thực và lưu cache {len(validated_cards)} thẻ.")
            return validated_cards

        except Exception as exc:
            last_error = exc
            wait_sec = 2.0 * attempt
            print(f"[CẢNH BÁO] Batch {batch_idx:02d} lỗi lần {attempt}: {exc}. Đợi {wait_sec:.0f}s...")
            time.sleep(wait_sec)

    raise RuntimeError(f"Không thể sinh Batch {batch_idx:02d} sau {max_retries} lần thử: {last_error}")


VIETNAMESE_DIACRITICS_RE = re.compile(
    r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ"
    r"ÀÁẠẢÃÂẦẤẬẨẪĂẰẮẶẲẴÈÉẸẺẼÊỀẾỆỂỄÌÍỊỈĨÒÓỌỎÕÔỒỐỘỔỖƠỜỚỢỞỠÙÚỤỦŨƯỪỨỰỬỮỲÝỴỶỸĐ]"
)
LATEX_INLINE_RE = re.compile(r"\$([^$]+)\$")
LATEX_TEXT_CMD_RE = re.compile(r"\\text\{[^{}]*\}")
PLAIN_SQRT_RE = re.compile(r"\bsqrt\s*\(", re.IGNORECASE)


def post_validate_dataset(dataset: KnowledgeCardDataset) -> dict[str, object]:
    """Bộ hậu kiểm tự động toàn bộ bộ dữ liệu `knowledge_cards.json`."""
    cards = dataset.cards
    chunk_ids = [c.chunk_id for c in cards]
    if len(chunk_ids) != len(set(chunk_ids)):
        raise ValueError("Phát hiện chunk_id bị trùng lặp!")

    # Kiểm tra chất lượng LaTeX và ngôn ngữ (Hiến pháp Điều khoản I)
    for c in cards:
        for kw in c.keywords:
            if kw.strip().lower() == "worked example":
                raise ValueError(f"Thẻ '{c.chunk_id}' chứa từ khóa tiếng Anh 'worked example'.")
        for field_name, text in (("title", c.title), ("summary", c.summary), ("content", c.content)):
            for expr in LATEX_INLINE_RE.findall(text):
                stripped_expr = LATEX_TEXT_CMD_RE.sub("", expr)
                if VIETNAMESE_DIACRITICS_RE.search(stripped_expr):
                    raise ValueError(
                        f"Thẻ '{c.chunk_id}' ({field_name}) chứa tiếng Việt có dấu trần trong math mode: '${expr}$'"
                    )
            outside_math = LATEX_INLINE_RE.sub("", text)
            if PLAIN_SQRT_RE.search(outside_math):
                raise ValueError(
                    f"Thẻ '{c.chunk_id}' ({field_name}) chứa plain-text 'sqrt(' ngoài LaTeX."
                )

    skill_grades: dict[str, int] = {}
    skill_prereqs: dict[str, set[str]] = {}
    for c in cards:
        if c.skill_id in skill_grades and skill_grades[c.skill_id] != c.grade:
            raise ValueError(f"Kỹ năng '{c.skill_id}' có khối lớp không nhất quán.")
        skill_grades[c.skill_id] = c.grade
        skill_prereqs.setdefault(c.skill_id, set()).update(c.prerequisites)

    # Kiểm tra toàn vẹn tham chiếu & thứ tự khối lớp sư phạm
    graph = nx.DiGraph()
    for skill_id, grade in skill_grades.items():
        graph.add_node(skill_id, grade=grade)

    for skill_id, prereqs in skill_prereqs.items():
        for prereq in prereqs:
            if prereq not in skill_grades:
                raise ValueError(
                    f"Kỹ năng '{skill_id}' tham chiếu tiên quyết không tồn tại: '{prereq}'."
                )
            if skill_grades[prereq] > skill_grades[skill_id]:
                raise ValueError(
                    f"Vi phạm logic sư phạm: '{prereq}' (Lớp {skill_grades[prereq]}) "
                    f"không thể là tiên quyết của '{skill_id}' (Lớp {skill_grades[skill_id]})."
                )
            graph.add_edge(prereq, skill_id, relation="PREREQUISITE_OF")

    if not nx.is_directed_acyclic_graph(graph):
        cycles = list(nx.simple_cycles(graph))
        raise ValueError(f"Đồ thị tiên quyết chứa chu trình: {cycles[:3]}")

    # Thống kê
    by_grade: dict[int, int] = {}
    by_domain: dict[str, int] = {}
    by_type: dict[str, int] = {}
    for c in cards:
        by_grade[c.grade] = by_grade.get(c.grade, 0) + 1
        by_domain[c.domain] = by_domain.get(c.domain, 0) + 1
        by_type[c.card_type] = by_type.get(c.card_type, 0) + 1

    return {
        "total_cards": len(cards),
        "total_skills": len(skill_grades),
        "total_prerequisite_edges": graph.number_of_edges(),
        "is_dag": True,
        "longest_prerequisite_chain_nodes": len(nx.dag_longest_path(graph)),
        "cards_by_grade": dict(sorted(by_grade.items())),
        "cards_by_domain": dict(sorted(by_domain.items())),
        "cards_by_type": dict(sorted(by_type.items())),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Sinh và hậu kiểm bộ Thẻ Tri thức Nguyên tử Toán THCS (GDPT 2018)."
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=6,
        help="Số thẻ mỗi lần gọi Gemini API (mặc định: 6).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Bỏ qua cache cũ và gọi lại Gemini API cho toàn bộ batch.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "data" / "knowledge_cards.json",
        help="Đường dẫn tệp JSON đầu ra.",
    )
    args = parser.parse_args()

    load_dotenv(PROJECT_ROOT / ".env")
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()

    if not api_key or api_key == "your_gemini_api_key_here":
        print("[LỖI] Thiếu GEMINI_API_KEY hợp lệ trong tệp .env.")
        return 1

    slots = build_planned_slots()
    batches = [
        slots[i : i + args.batch_size] for i in range(0, len(slots), args.batch_size)
    ]
    print(
        f"[INFO] Kế hoạch sinh {len(slots)} thẻ từ {len(CURRICULUM_BLUEPRINT)} kỹ năng "
        f"({len(batches)} batch, model={model_name})."
    )

    client = genai.Client(api_key=api_key)
    cache_dir = PROJECT_ROOT / ".cache" / "knowledge_cards"

    all_cards: list[KnowledgeCard] = []
    for idx, batch_slots in enumerate(batches, start=1):
        cards = generate_batch_with_cache(
            client=client,
            model_name=model_name,
            batch_idx=idx,
            batch_slots=batch_slots,
            cache_dir=cache_dir,
            force=args.force,
        )
        all_cards.extend(cards)

    dataset = KnowledgeCardDataset(
        version="1.0.0",
        curriculum="Chương trình Giáo dục Phổ thông 2018 — Toán THCS (Lớp 6–9)",
        generated_by=model_name,
        cards=all_cards,
    )

    stats = post_validate_dataset(dataset)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(dataset.model_dump(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("\n[THÀNH CÔNG] Đã xuất và hậu kiểm 100%:", args.output)
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
