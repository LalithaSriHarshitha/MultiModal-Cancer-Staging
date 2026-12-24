"""Encoder-classifier architecture of the base paper (Sec. III-A, Fig. 2, Table VI).

One encoder per modality, one classifier per modality combination that takes the
concatenated encoder features. Encoder/classifier parameters are aggregated
separately at the server (Eqs. 7, 8).
"""
import torch
from torch import nn
import torch.nn.functional as F

MODS = ["mrna", "image", "clinical"]
IN_DIM = {"mrna": 20530, "image": 150, "clinical": 10}

MRNA_DEPTHS = {  # Table VI (hidden widths after the input layer)
    "small": [4096, 2048, 512, 128, 64, 32],
    "medium": [8192, 4096, 2048, 512, 128, 64, 32],
    "large": [16384, 8192, 4096, 2048, 512, 128, 64, 32],
}


DROPOUT = 0.0       # optional dropout on the mRNA encoder's first hidden layer (authors' model class defines 0.3)


def mlp(dims, drop=0.0):
    layers = []
    for i, (a, b) in enumerate(zip(dims[:-1], dims[1:])):
        layers += [nn.Linear(a, b), nn.ReLU()]
        if i == 0 and drop > 0:
            layers.append(nn.Dropout(drop))
    return nn.Sequential(*layers)


def make_encoder(mod, mrna_depth="medium"):
    if mod == "mrna":
        return mlp([IN_DIM["mrna"]] + MRNA_DEPTHS[mrna_depth], DROPOUT)
    return mlp([IN_DIM[mod], 64])            # image / clinical: 1 hidden layer (authors' repo)


def enc_out_dim(mod, mrna_depth="medium"):
    return MRNA_DEPTHS[mrna_depth][-1] if mod == "mrna" else 64


def combo_key(mods):
    return "+".join(sorted(mods, key=MODS.index))


def make_classifier(mods, n_classes, mrna_depth="medium"):
    d = sum(enc_out_dim(m, mrna_depth) for m in mods)
    return nn.Sequential(nn.Linear(d, 32), nn.ReLU(), nn.Linear(32, n_classes))


class MultiModalNet(nn.Module):
    def __init__(self, mods, n_classes, mrna_depth="medium"):
        super().__init__()
        self.mods = sorted(mods, key=MODS.index)
        self.encoders = nn.ModuleDict({m: make_encoder(m, mrna_depth) for m in self.mods})
        self.classifier = make_classifier(self.mods, n_classes, mrna_depth)

    def forward(self, x):
        z = torch.cat([self.encoders[m](x[m]) for m in self.mods], dim=1)
        return F.log_softmax(self.classifier(z), dim=1)
