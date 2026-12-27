//! One spoken request in, text out.

use tinyasr::{Models, Transcription, Word};

pub struct Recognizer {
    pub models: Models,
    /// Used when the client names no language.
    pub language: String,
    pub beam: usize,
    /// Phrases (device and room names) the beam search is nudged towards.
    pub phrases: Vec<String>,
}

impl Recognizer {
    /// The model's code for a requested language: "pl", "PL" and "pl-PL" all mean "pl".
    pub fn resolve(&self, asked: Option<&str>) -> Result<String, String> {
        let asked = asked.map(str::trim).filter(|l| !l.is_empty()).unwrap_or(&self.language);
        let langs = self.models.langs();
        let find = |l: &str| langs.iter().find(|c| c.eq_ignore_ascii_case(l)).map(|c| c.to_string());
        let base = asked.split(['-', '_']).next().unwrap_or(asked);
        find(asked)
            .or_else(|| find(base))
            .ok_or_else(|| format!("language {asked:?} is not supported, only: {}", langs.join(", ")))
    }

    /// `lang`: a code from [`Self::resolve`]. `extra`: phrases sent with this request.
    pub fn transcribe(&self, pcm: &[f32], lang: &str, extra: &[String]) -> Result<String, String> {
        let text = self.pass(pcm, lang, extra, self.beam)?;
        if text.is_empty() && self.beam > 1 {
            // the beam search can come out empty on a very short command the greedy search does hear
            return self.pass(pcm, lang, &[], 1);
        }
        Ok(text)
    }

    fn pass(&self, pcm: &[f32], lang: &str, extra: &[String], beam: usize) -> Result<String, String> {
        let mut t = Transcription::new(&self.models, lang, beam)?;
        let phrases: Vec<&str> = self.phrases.iter().chain(extra).map(String::as_str).collect();
        if beam > 1 && !phrases.is_empty() {
            t.set_context_phrases(&phrases, 0.0); // 0: the library's default strength
        }
        t.push(pcm);
        t.finish();
        Ok(join(t.flatten()))
    }
}

fn join(words: impl Iterator<Item = Word>) -> String {
    let mut text = String::new();
    for w in words {
        if !w.join && !text.is_empty() {
            text.push(' ');
        }
        text.push_str(&w.text);
    }
    text.trim().to_string()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn joins_words() {
        let w = |t: &str, join| Word { text: t.into(), start: 0.0, end: 0.0, join };
        assert_eq!(join([w("Włącz", false), w("światło", false), w(".", true)].into_iter()), "Włącz światło.");
        assert_eq!(join([].into_iter()), "");
    }
}
