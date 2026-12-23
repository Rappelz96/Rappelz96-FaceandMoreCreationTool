# Models

The Windows release includes these models. They are separate from the Python source.

- face_landmarker.task and selfie_multiclass_256x256.tflite: Google MediaPipe,
  Apache-2.0, https://ai.google.dev/edge/mediapipe/solutions/guide
- depth_anything_v2_small.onnx: Depth Anything V2 Small, Yang et al. (2024),
  ONNX export by onnx-community, Apache-2.0,
  https://huggingface.co/onnx-community/depth-anything-v2-small
- flame2023_open.npz: FLAME 2023 Open, Max Planck Institute for Intelligent Systems,
  CC BY 4.0, https://creativecommons.org/licenses/by/4.0/
  Official model terms: https://flame.is.tue.mpg.de/modellicense.html
  Modified for FaceForge: neutral mesh and first 40 identity modes converted to NumPy.
  Citation: Li, Bolkart, Black, Li and Romero, Learning a model of facial shape and
  expression from 4D scans, ACM Transactions on Graphics (2017).
  https://doi.org/10.1145/3130800.3130813

faceforge/flame_expression.json holds the first 50 expression modes of the same Open model (skin vertices,
float16, compressed), under the same CC BY 4.0 terms.

Only the Open model is bundled. Academic FLAME versions, albedo/texture spaces
and Blender add-ons supplied separately by the user are excluded.
The official Open-model terms additionally prohibit pornographic, libelous,
misleading and defamatory uses; consult the linked official terms.
