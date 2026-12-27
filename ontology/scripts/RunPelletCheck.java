import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.TreeSet;

import org.semanticweb.owlapi.apibinding.OWLManager;
import org.semanticweb.owlapi.formats.RDFXMLDocumentFormat;
import org.semanticweb.owlapi.model.AxiomType;
import org.semanticweb.owlapi.model.IRI;
import org.semanticweb.owlapi.model.OWLAxiom;
import org.semanticweb.owlapi.model.OWLClass;
import org.semanticweb.owlapi.model.OWLDataFactory;
import org.semanticweb.owlapi.model.OWLNamedIndividual;
import org.semanticweb.owlapi.model.OWLObjectProperty;
import org.semanticweb.owlapi.model.OWLOntology;
import org.semanticweb.owlapi.model.OWLOntologyManager;
import org.semanticweb.owlapi.reasoner.InferenceType;
import org.semanticweb.owlapi.reasoner.OWLReasoner;
import org.semanticweb.owlapi.reasoner.OWLReasonerFactory;
import org.semanticweb.owlapi.util.InferredAxiomGenerator;
import org.semanticweb.owlapi.util.InferredClassAssertionAxiomGenerator;
import org.semanticweb.owlapi.util.InferredOntologyGenerator;
import org.semanticweb.owlapi.util.InferredPropertyAssertionGenerator;

import com.clarkparsia.pellet.owlapiv3.PelletReasonerFactory;

/**
 * Headless run of the Pellet reasoner that is installed as the Protégé plug-in.
 * Prints consistency, timing, every inferred local type and object-property
 * assertion (asserted ones included, so the caller subtracts the asserted graph)
 * and writes the inferred class/property assertions as RDF/XML.
 *
 * Usage: RunPelletCheck <input.owl> <inferred-output.owl> [base-prefix]
 * Exit code 2 = inconsistent ontology (no inferred file is written).
 */
public class RunPelletCheck {
    public static void main(String[] args) throws Exception {
        if (args.length < 2) {
            System.err.println("Usage: RunPelletCheck <input.owl> <inferred-output.owl> [base-prefix]");
            System.exit(1);
        }
        File input = new File(args[0]);
        File output = new File(args[1]);
        String base = args.length > 2 ? args[2] : "http://example.org/marketing-research-ontology#";

        OWLOntologyManager manager = OWLManager.createOWLOntologyManager();
        OWLOntology ontology = manager.loadOntologyFromOntologyDocument(input);
        OWLDataFactory factory = manager.getOWLDataFactory();

        System.out.println("input=" + input.getPath());
        System.out.println("inputSha256=" + sha256(input));
        System.out.println("ontologyIRI=" + ontology.getOntologyID().getOntologyIRI());
        System.out.println("versionIRI=" + ontology.getOntologyID().getVersionIRI());
        System.out.println("javaVersion=" + System.getProperty("java.version") + " (" + System.getProperty("java.vendor") + ")");
        System.out.println("owlapiVersion=" + org.semanticweb.owlapi.util.VersionInfo.getVersionInfo().getVersion());
        System.out.println("pelletVersion=" + pelletVersion());
        System.out.println("swrlRules=" + ontology.getAxioms(AxiomType.SWRL_RULE).size());
        System.out.println("logicalAxioms=" + ontology.getLogicalAxiomCount());
        System.out.println("localIndividuals=" + countLocal(ontology, base));

        OWLReasonerFactory reasonerFactory = new PelletReasonerFactory();
        long t0 = System.nanoTime();
        OWLReasoner reasoner = reasonerFactory.createReasoner(ontology);
        boolean consistent = reasoner.isConsistent();
        long t1 = System.nanoTime();
        System.out.println("reasonerName=" + reasoner.getReasonerName() + " " + reasoner.getReasonerVersion().getMajor()
            + "." + reasoner.getReasonerVersion().getMinor() + "." + reasoner.getReasonerVersion().getPatch());
        System.out.println("consistent=" + consistent);
        System.out.println("consistencyMillis=" + (t1 - t0) / 1_000_000L);
        if (!consistent) {
            System.out.println("result=INCONSISTENT");
            reasoner.dispose();
            System.exit(2);
        }

        reasoner.precomputeInferences(InferenceType.CLASS_HIERARCHY, InferenceType.CLASS_ASSERTIONS,
            InferenceType.OBJECT_PROPERTY_ASSERTIONS);
        long t2 = System.nanoTime();
        System.out.println("precomputeMillis=" + (t2 - t1) / 1_000_000L);
        Set<OWLClass> unsat = reasoner.getUnsatisfiableClasses().getEntitiesMinusBottom();
        System.out.println("unsatisfiableClasses=" + unsat.size());

        TreeSet<String> lines = new TreeSet<>();
        for (OWLNamedIndividual individual : ontology.getIndividualsInSignature()) {
            if (!individual.getIRI().toString().startsWith(base)) {
                continue;
            }
            for (OWLClass type : reasoner.getTypes(individual, false).getFlattened()) {
                if (type.getIRI().toString().startsWith(base)) {
                    lines.add("type " + local(individual.getIRI(), base) + " " + local(type.getIRI(), base));
                }
            }
            for (OWLObjectProperty property : ontology.getObjectPropertiesInSignature()) {
                if (!property.getIRI().toString().startsWith(base)) {
                    continue;
                }
                for (OWLNamedIndividual value : reasoner.getObjectPropertyValues(individual, property).getFlattened()) {
                    lines.add("prop " + local(individual.getIRI(), base) + " " + local(property.getIRI(), base)
                        + " " + local(value.getIRI(), base));
                }
            }
        }
        long t3 = System.nanoTime();
        System.out.println("queryMillis=" + (t3 - t2) / 1_000_000L);
        for (String line : lines) {
            System.out.println(line);
        }

        List<InferredAxiomGenerator<? extends OWLAxiom>> generators = new ArrayList<>();
        generators.add(new InferredClassAssertionAxiomGenerator());
        generators.add(new InferredPropertyAssertionGenerator());
        InferredOntologyGenerator generator = new InferredOntologyGenerator(reasoner, generators);
        OWLOntology inferred = manager.createOntology(
            IRI.create(ontology.getOntologyID().getOntologyIRI().get().toString() + "/inferred"));
        generator.fillOntology(factory, inferred);
        System.out.println("inferredAxioms=" + inferred.getAxiomCount());
        try (FileOutputStream stream = new FileOutputStream(output)) {
            manager.saveOntology(inferred, new RDFXMLDocumentFormat(), stream);
        }
        System.out.println("inferredOutput=" + output.getPath());
        reasoner.dispose();
        System.out.println("result=OK");
    }

    private static int countLocal(OWLOntology ontology, String base) {
        int count = 0;
        for (OWLNamedIndividual individual : ontology.getIndividualsInSignature()) {
            if (individual.getIRI().toString().startsWith(base)) {
                count++;
            }
        }
        return count;
    }

    private static String local(IRI iri, String base) {
        String text = iri.toString();
        return text.startsWith(base) ? text.substring(base.length()) : text;
    }

    private static String pelletVersion() {
        try {
            return org.mindswap.pellet.utils.VersionInfo.getInstance().getVersionString();
        } catch (Throwable error) {
            return "unknown (" + error.getClass().getSimpleName() + ")";
        }
    }

    private static String sha256(File file) throws Exception {
        MessageDigest digest = MessageDigest.getInstance("SHA-256");
        try (InputStream stream = new FileInputStream(file)) {
            byte[] buffer = new byte[65536];
            int read;
            while ((read = stream.read(buffer)) > 0) {
                digest.update(buffer, 0, read);
            }
        }
        StringBuilder text = new StringBuilder();
        for (byte b : digest.digest()) {
            text.append(String.format("%02x", b));
        }
        return text.toString();
    }
}
