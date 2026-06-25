"""OMNI multimodal session + modality fusion (spec §3).

For v0.1, all 4 processors are deterministic stubs (no real CV/ASR) but the
fusion + dominant-modality logic is real, and a single text input flows
through end-to-end. The voice backend (STT) is documented as a known gap.
"""
